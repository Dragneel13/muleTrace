"""Generate a PBKDF2-HMAC-SHA256 hash for MULE_ACCESS_CODE_HASH."""
import getpass
import hashlib
import secrets
import sys


def make_hash(code: str, iterations: int = 260_000) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', code.encode('utf-8'), bytes.fromhex(salt), iterations).hex()
    return f'pbkdf2_sha256${iterations}${salt}${digest}'


def main():
    code = getpass.getpass('Enter demo access code (min 12 chars recommended): ')
    if len(code) < 8:
        print('Access code must be at least 8 characters.', file=sys.stderr)
        sys.exit(1)
    confirm = getpass.getpass('Confirm access code: ')
    if code != confirm:
        print('Access codes did not match.', file=sys.stderr)
        sys.exit(1)
    print(make_hash(code))


if __name__ == '__main__':
    main()
