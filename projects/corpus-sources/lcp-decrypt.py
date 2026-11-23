import json
import sys
import subprocess
import base64
import hashlib
import argparse

def derive_basic_user_key(passphrase):
    return hashlib.sha256(passphrase.encode('utf-8')).hexdigest()

def run_openssl_decrypt(key_hex, iv_hex, data_b64):
    ciphertext = base64.b64decode(data_b64)
    with open("temp_cipher.bin", "wb") as f:
        f.write(ciphertext)

    cmd = [
        "/opt/homebrew/bin/openssl", "enc", 
        "-aes-256-cbc", 
        "-K", key_hex, 
        "-iv", iv_hex, 
        "-d", "-in", "temp_cipher.bin", "-out", "temp_dec.bin"
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        with open("temp_dec.bin", "rb") as f:
            return f.read()
    except subprocess.CalledProcessError:
        return None

def find_hashed_passphrase(node):
    """Find 'lcp_hashed_passphrase' anywhere in a webpub/OPDS manifest.

    Internet Archive nests it inside the acquisition link's 'properties'
    object, not at the top level:
        links[] -> properties -> lcp_hashed_passphrase
    so a top-level .get() misses it.
    """
    if isinstance(node, dict):
        val = node.get('lcp_hashed_passphrase')
        if isinstance(val, str) and val:
            return val
        for v in node.values():
            found = find_hashed_passphrase(v)
            if found:
                return found
    elif isinstance(node, list):
        for v in node:
            found = find_hashed_passphrase(v)
            if found:
                return found
    return None


def check_passphrase(license_path, webpub_path, passphrase):
    with open(webpub_path, 'r') as f:
        webpub = json.load(f)

    hashed_pass_b64 = find_hashed_passphrase(webpub)
    if not hashed_pass_b64:
        print("Error: 'lcp_hashed_passphrase' not found in webpub manifest.")
        return False

    candidate_hash = hashlib.sha256(passphrase.encode('utf-8')).digest()
    candidate_b64 = base64.b64encode(candidate_hash).decode('utf-8')

    if candidate_b64 != hashed_pass_b64:
        print("FAIL: passphrase does not match the manifest hash.")
        return False

    print("PASS: sha256(passphrase) matches the manifest lcp_hashed_passphrase.")
    print(f"  manifest hash : {hashed_pass_b64}")
    print(f"  candidate hash: {candidate_b64}")
    return True

def decrypt_license(license_path, passphrase):
    with open(license_path, 'r') as f:
        lic = json.load(f)

    profile = lic['encryption']['profile']
    print(f"License Profile: {profile}")

    if profile == "http://readium.org/lcp/profile-1.0":
        print("DIAGNOSTIC: Production profile detected. This requires confidential EDRLab cryptographic material.")
        print("The basic SHA-256 derivation is insufficient for production licenses.")
        sys.exit(1)
    
    if profile == "http://readium.org/lcp/basic-profile":
        print("Basic profile detected. Attempting derivation...")
        user_key_hex = derive_basic_user_key(passphrase)
        license_id = lic['id']
        key_check_b64 = lic['encryption']['user_key']['key_check']
        
        full_data = base64.b64decode(key_check_b64)
        iv = full_data[:16]
        ciphertext = full_data[16:]
        
        with open("temp_cipher.bin", "wb") as f:
            f.write(ciphertext)
            
        decrypted = run_openssl_decrypt(user_key_hex, iv.hex(), base64.b64encode(ciphertext).decode())
        
        if decrypted and license_id.encode() in decrypted:
            print("SUCCESS: key_check verified!")
            # Proceed to content key
            content_key_b64 = lic['encryption']['content_key']['encrypted_value']
            ck_data = base64.b64decode(content_key_b64)
            ck_iv = ck_data[:16]
            ck_cipher = ck_data[16:]
            
            with open("temp_cipher.bin", "wb") as f:
                f.write(ck_cipher)
                
            res = run_openssl_decrypt(user_key_hex, ck_iv.hex(), base64.b64encode(ck_cipher).decode())
            if res:
                print(f"Content Key (hex): {res[:32].hex()}")
                sys.exit(0)
        else:
            print("FAILURE: key_check verification failed.")
            sys.exit(1)
    else:
        print(f"Unsupported profile: {profile}")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Readium LCP License Helper")
    parser.add_argument("license", nargs="?", help="Path to license JSON")
    parser.add_argument("passphrase", nargs="?", help="User passphrase")
    parser.add_argument("--check-passphrase", action="store_true", help="Verify passphrase against webpub manifest")
    parser.add_argument("--webpub", help="Path to webpub manifest JSON (required for --check-passphrase)")

    args = parser.parse_args()

    if args.check_passphrase:
        if not args.webpub or not args.license or not args.passphrase:
            print("Usage: python lcp-decrypt.py --check-passphrase <license.json> --webpub <webpub.json> <passphrase>")
            sys.exit(1)
        
        # Fix argument ordering for check-passphrase mode
        # Since the parser might be confused by positional args with flags, 
        # we handle it based on provided args.
        # Correct usage: python lcp-decrypt.py --check-passphrase <lic> --webpub <web> <pass>
        # But standard argparse puts positionals in order.
        
        # To keep it simple: we expect: --check-passphrase <lic_path> --webpub <web_path> <passphrase>
        # In this case, args.license is <lic_path>, args.webpub is <web_path>, args.passphrase is <passphrase>
        
        if check_passphrase(args.license, args.webpub, args.passphrase):
            print("PASS: Passphrase is correct.")
            sys.exit(0)
        else:
            print("FAIL: Passphrase is incorrect.")
            sys.exit(1)

    if args.license and args.passphrase:
        decrypt_license(args.license, args.passphrase)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
