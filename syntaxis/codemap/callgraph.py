#!/usr/bin/env python3
"""
callgraph.py — Extract a call graph from a C codebase using clang's AST parser.

Usage: callgraph.py <codebase-root> [--max-edges N] [--out FILE]

Produces an adjacency list (caller -> callee) of function call relationships,
capped at --max-edges edges (default: 200).

Approach:
  1. Use universal-ctags to find all function definitions (name, file, lines).
  2. Run clang -Xclang -ast-dump=json on each .c file to get the AST.
  3. Parse the AST to find CallExpr nodes within each function body.
  4. Resolve callees via DeclRefExpr.referencedDecl.name.
  5. Filter to only caller→callee pairs where both are defined in the codebase.
  6. Output a compact adjacency list.

Why not regex? A regex approach cannot distinguish function calls from
macro invocations, function pointer arithmetic, or calls inside comments/
strings. clang's AST gives us the actual semantic call graph.
"""

import json
import os
import subprocess
import sys
import argparse
from collections import defaultdict
from pathlib import Path

# ─── Helpers ─────────────────────────────────────────────────────────────────

def find_c_files(root, skip_patterns=None):
    """Find all .c files, excluding vendor/build directories."""
    if skip_patterns is None:
        skip_patterns = ['.git/', 'node_modules/', 'vendor/', 'third-party/',
                         '/asf/', '/obj/', '/build/', '/dist/', 'JuceLibraryCode/',
                         '/Builds/']
    results = []
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            if fn.endswith('.c') and not fn.startswith('  '):
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, root)
                skip = any(p in full for p in skip_patterns)
                if not skip:
                    results.append(full)
    return sorted(results)


def run_ctags(files, root):
    """Run universal-ctags to get function definitions with line ranges.
    Returns: dict of {func_name: {'file': rel_path, 'start': line, 'end': line}}"""
    ctags_bin = '/opt/homebrew/bin/ctags' if os.path.exists('/opt/homebrew/bin/ctags') else 'ctags'
    try:
        cmd = [ctags_bin, '--output-format=json', '--fields=+neKz',
               '--c-kinds=f', '-f', '-'] + files
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return {}

    funcs = {}
    for line in result.stdout.strip().split('\n'):
        if not line:
            continue
        try:
            tag = json.loads(line)
        except json.JSONDecodeError:
            continue
        name = tag.get('name', '')
        path = tag.get('path', '')
        start = tag.get('line', 0)
        end = tag.get('end', start)
        if name and path and start:
            rel = os.path.relpath(path, root) if os.path.isabs(path) else path
            funcs[name] = {
                'file': rel,
                'start': int(start),
                'end': int(end) if end else int(start),
            }
    return funcs


def find_include_dirs(root, c_file):
    """Guess include directories for a C file based on the codebase structure."""
    incs = set()
    # Always include the file's own directory
    incs.add(os.path.dirname(c_file))
    # Common include directories in the codebase
    for candidate in ['src', 'include', 'common', 'libavr32/src',
                      'libavr32/test/include', 'avr32/src',
                      'libavr32/asf', 'libavr32/asf/avr32/utils',
                      'libavr32/asf/avr32/drivers',
                      'libavr32/asf/avr32/utils/preprocessor']:
        d = os.path.join(root, candidate)
        if os.path.isdir(d):
            incs.add(d)
    # Add parent of the file's directory (for ../../style includes)
    parent = os.path.dirname(os.path.dirname(c_file))
    if os.path.isdir(parent):
        incs.add(parent)
    return list(incs)


def parse_ast_calls(ast_json, known_funcs):
    """Parse a clang JSON AST and extract caller->callee relationships.
    Returns list of (caller, callee) tuples."""
    edges = []

    def find_all(node, kind_name, results=None):
        if results is None:
            results = []
        if isinstance(node, dict):
            if node.get("kind") == kind_name:
                results.append(node)
            for v in node.values():
                if isinstance(v, list):
                    for item in v:
                        find_all(item, kind_name, results)
                elif isinstance(v, dict):
                    find_all(v, kind_name, results)
        elif isinstance(node, list):
            for item in node:
                find_all(item, kind_name, results)
        return results

    try:
        tree = json.loads(ast_json)
    except json.JSONDecodeError:
        return edges

    funcs = find_all(tree, "FunctionDecl")
    for f in funcs:
        name = f.get("name", "?")
        # Must have a body (CompoundStmt)
        has_body = any(
            isinstance(c, dict) and c.get("kind") in ("CompoundStmt", "StmtExpr")
            for c in f.get("inner", [])
        )
        if not has_body:
            continue
        # Skip implicit/system declarations
        if f.get("isImplicit") and not f.get("loc"):
            continue

        # Find all CallExpr within this function's body
        calls = []
        for child in f.get("inner", []):
            calls.extend(find_all(child, "CallExpr"))

        seen_callees = set()
        for call in calls:
            # Find the callee name via DeclRefExpr.referencedDecl
            decl_refs = find_all(call, "DeclRefExpr")
            callee = None
            for dr in decl_refs:
                ref = dr.get("referencedDecl", {})
                ref_kind = ref.get("kind", "")
                ref_name = ref.get("name", "")
                if ref_kind == "FunctionDecl" and ref_name:
                    callee = ref_name
                    break
            if not callee:
                # Fallback: check for function-typed DeclRefExpr
                for dr in decl_refs:
                    ref = dr.get("referencedDecl", {})
                    ref_name = ref.get("name", "")
                    qual_type = dr.get("type", {}).get("qualType", "")
                    if ref_name and "(" in qual_type:
                        callee = ref_name
                        break
            if callee and callee not in seen_callees:
                seen_callees.add(callee)
                edges.append((name, callee))

    return edges


def extract_call_graph(root, max_edges=200, verbose=False):
    """Extract call graph from a C codebase.
    Returns: (edges, func_index) where edges is a list of (caller, callee) tuples
    and func_index maps function names to their defining files."""
    c_files = find_c_files(root)
    if not c_files:
        print("No C source files found.", file=sys.stderr)
        return [], {}

    if verbose:
        print(f"Found {len(c_files)} C source files", file=sys.stderr)

    # Step 1: Use ctags to find all function definitions
    func_index = run_ctags(c_files, root)
    if verbose:
        print(f"ctags found {len(func_index)} function definitions", file=sys.stderr)

    known_funcs = set(func_index.keys())

    # Step 2: Run clang on each file to extract calls
    all_edges = set()
    files_processed = 0
    files_failed = 0

    for c_file in c_files:
        inc_dirs = find_include_dirs(root, c_file)
        inc_flags = []
        for d in inc_dirs:
            inc_flags.extend(['-I', d])

        try:
            cmd = ['clang', '-Xclang', '-ast-dump=json', '-fsyntax-only',
                   '-Wno-everything'] + inc_flags + [c_file]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode != 0 and not result.stdout:
                files_failed += 1
                continue

            edges = parse_ast_calls(result.stdout, known_funcs)
            for caller, callee in edges:
                # Only track calls where the caller is defined in our codebase
                if caller in known_funcs:
                    all_edges.add((caller, callee))
            files_processed += 1
        except subprocess.TimeoutExpired:
            files_failed += 1
            continue
        except Exception:
            files_failed += 1
            continue

    if verbose:
        print(f"Processed {files_processed} files, {files_failed} failed", file=sys.stderr)
        print(f"Raw edges: {len(all_edges)}", file=sys.stderr)

    # Step 3: Filter to edges where both caller and callee are in-codebase
    # This removes calls to library functions (printf, malloc, etc.)
    internal_edges = [(c, e) for c, e in all_edges if e in known_funcs]
    # Also keep external calls but mark them differently
    external_edges = [(c, e) for c, e in all_edges if e not in known_funcs]

    if verbose:
        print(f"Internal edges (both in codebase): {len(internal_edges)}", file=sys.stderr)
        print(f"External edges (callee is library): {len(external_edges)}", file=sys.stderr)

    # Step 4: Prioritize internal edges, then fill with external
    edges_to_output = list(internal_edges)
    if len(edges_to_output) < max_edges:
        remaining = max_edges - len(edges_to_output)
        edges_to_output.extend(external_edges[:remaining])
    else:
        edges_to_output = edges_to_output[:max_edges]

    return edges_to_output, func_index


def format_adjacency_list(edges, func_index, root):
    """Format edges as a markdown adjacency list, grouped by caller."""
    # Group by caller
    by_caller = defaultdict(list)
    for caller, callee in edges:
        by_caller[caller].append(callee)

    lines = []
    for caller in sorted(by_caller.keys()):
        callees = sorted(by_caller[caller])
        # Show the file for context
        func_info = func_index.get(caller, {})
        file_hint = func_info.get('file', '?')
        lines.append(f"  {caller} [{file_hint}]")
        for callee in callees:
            if callee in func_index:
                lines.append(f"    -> {callee}")
            else:
                lines.append(f"    -> {callee}  (external)")
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Extract a call graph from a C codebase using clang AST')
    parser.add_argument('root', help='Codebase root directory')
    parser.add_argument('--max-edges', type=int, default=200,
                        help='Maximum edges to output (default: 200)')
    parser.add_argument('--out', help='Write to file instead of stdout')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Print progress to stderr')
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print(f"Error: {root} is not a directory", file=sys.stderr)
        sys.exit(1)

    edges, func_index = extract_call_graph(
        root, max_edges=args.max_edges, verbose=args.verbose)

    output_lines = []
    output_lines.append(f"# Call Graph: {os.path.basename(root)}")
    output_lines.append(f"# Edges: {len(edges)} (capped at {args.max_edges})")
    output_lines.append(f"# Functions: {len(func_index)}")
    output_lines.append("")
    output_lines.append("## Adjacency List (caller -> callee)")
    output_lines.append("")
    output_lines.append("```")
    output_lines.append(format_adjacency_list(edges, func_index, root))
    output_lines.append("```")
    output_lines.append("")
    output_lines.append("---")

    output = '\n'.join(output_lines)

    if args.out:
        with open(args.out, 'w') as f:
            f.write(output)
        size = os.path.getsize(args.out)
        print(f"Wrote {args.out} ({size} bytes, {len(edges)} edges)",
              file=sys.stderr)
    else:
        print(output)


if __name__ == '__main__':
    main()