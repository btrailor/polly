import re, os, subprocess

OP_H = '/Users/brettgershon/aleph/apps/bees/src/op.h'
OP_C = '/Users/brettgershon/aleph/apps/bees/src/op.c'
OUT = '/tmp/usertype_probe3'
os.makedirs(OUT, exist_ok=True)

op_h = open(OP_H).read()
op_c = open(OP_C).read()


def enum_body(src, tag):
    i = src.index(tag)
    s = src.rindex('typedef enum', 0, i)
    j = src.index('{', s)
    d = 0
    for k in range(j, len(src)):
        if src[k] == '{':
            d += 1
        elif src[k] == '}':
            d -= 1
            if d == 0:
                return src[j + 1:k]


def enum_entries(body):
    b = re.sub(r'//[^\n]*', '', body)
    b = re.sub(r'/\*.*?\*/', '', b, flags=re.S)
    out = []
    for p in b.split(','):
        p = p.strip()
        if not p:
            continue
        if '=' in p:
            n, v = [x.strip() for x in p.split('=', 1)]
            out.append((n, int(v, 0)))
        else:
            out.append((p, None))
    return out


def block(src, marker):
    i = src.index(marker)
    j = src.index('{', i)
    d = 0
    for k in range(j, len(src)):
        if src[k] == '{':
            d += 1
        elif src[k] == '}':
            d -= 1
            if d == 0:
                return src[j + 1:k]


ids = enum_entries(enum_body(op_h, 'op_id_t'))
body_ids = ids[:-1]
resolved = []
nxt = 0
for n, v in body_ids:
    if v is None:
        v = nxt
    resolved.append((n, v))
    nxt = v + 1
sentinel_val = resolved[-1][1] + 1

inits = [x.strip() for x in re.findall(r'\b(eOp[A-Za-z0-9_]+)\b',
                                      block(op_c, 'const op_id_t userOpTypes[NUM_USER_OP_TYPES]'))]
print('real userOpTypes[] initializers :', len(inits))
print('slots today (numOpClasses-4)    :', sentinel_val - 4)
print()


def emit(fname, init_list, new_ops, label):
    enum_lines = ['  %s = %d,' % (n, v) for n, v in resolved]
    for i, nm in enumerate(new_ops):
        enum_lines.append('  %s = %d,' % (nm, sentinel_val + i))
    enum_lines.append('  numOpClasses = %d' % (sentinel_val + len(new_ops)))

    L = []
    L.append('#include <stdio.h>')
    L.append('typedef enum {')
    L.extend(enum_lines)
    L.append('} op_id_t;')
    L.append('#define NUM_USER_OP_TYPES (numOpClasses - 4)')
    L.append('const op_id_t userOpTypes[NUM_USER_OP_TYPES] = {')
    L.extend('  %s,' % x for x in init_list)
    L.append('};')
    L.append('int main(void){')
    L.append('  int n = (int)(sizeof(userOpTypes)/sizeof(op_id_t));')
    L.append('  printf("scenario : %s\\n", "' + label + '");')
    L.append('  printf("slots=%d  initializers=%d\\n", n, '
             + str(len(init_list)) + ');')
    L.append('  int dropped = 0;')
    for nm in new_ops:
        L.append('  { int f = -1; for (int i=0;i<n;i++) if (userOpTypes[i]==%s) f=i;' % nm)
        L.append('    printf("    %-12s -> %s\\n", "' + nm + '", '
                 'f < 0 ? "NOT USER-CREATABLE (silently dropped)" : "user-creatable at slot");'
                 '    if (f < 0) dropped++; }')
    L.append('  int dup = 0;')
    L.append('  for (int i=0;i<n;i++) for (int j=i+1;j<n;j++) if (userOpTypes[i]==userOpTypes[j]) dup++;')
    L.append('  printf("    duplicate slots wasted : %d\\n", dup);')
    L.append('  printf("    new operators dropped  : %d\\n", dropped);')
    L.append('  return 0;')
    L.append('}')

    path = os.path.join(OUT, fname)
    open(path, 'w').write('\n'.join(L) + '\n')

    r = subprocess.run(['clang', '-std=c11', '-Wall', '-c', fname, '-o', fname[:-2] + '.o'],
                       cwd=OUT, capture_output=True, text=True)
    print('=' * 62)
    print(fname, '|', label)
    excess = [l.strip() for l in (r.stderr or '').splitlines() if 'excess' in l]
    print('  compiler :', excess[0] if excess else '(no excess-initializer warning)')
    if r.returncode == 0:
        link = subprocess.run(['clang', '-std=c11', fname, '-o', fname[:-2] + '.bin'],
                              cwd=OUT, capture_output=True, text=True)
        if link.returncode == 0:
            out = subprocess.run(['./' + fname[:-2] + '.bin'], cwd=OUT, capture_output=True, text=True)
            print(out.stdout.rstrip())
        else:
            print('  LINK FAILED:', link.stderr.strip()[:200])
    else:
        print('  COMPILE FAILED')
    print()


emit('A0.c', inits, [], 'A0: repo exactly as it is today (no new operator)')
emit('A1.c', inits + ['eOpFooNew'], ['eOpFooNew'], 'A1: as-is + 1 new op appended (README-OP-GUIDE method)')
emit('A3.c', inits + ['eOpFooNew', 'eOpBarNew', 'eOpBazNew'],
     ['eOpFooNew', 'eOpBarNew', 'eOpBazNew'], 'A3: as-is + 3 new ops appended')
emit('B1.c', inits[:62] + ['eOpFooNew'], ['eOpFooNew'], 'B1: excess dups pruned first, + 1 new op appended')
