# 비밀번호 해시 (표준 라이브러리 scrypt). .env에는 해시만 둔다: scrypt$<소금 hex>$<해시 hex>
# 해시 만들기: uv run python -m auth.password   (비밀번호를 두 번 묻고 .env에 넣을 줄을 보여 준다. 비밀번호는 화면에 안 보인다)
import getpass
import hashlib
import hmac
import os

N, R, P = 2 ** 14, 8, 1   # scrypt 비용 (메모리 약 16MB)
PREFIX = 'scrypt'

def _digest(password: str, salt: bytes) -> bytes:
  return hashlib.scrypt(password.encode('utf-8'), salt=salt, n=N, r=R, p=P)

def hash_password(password: str, salt: bytes | None = None) -> str:
  salt = salt or os.urandom(16)
  return f'{PREFIX}${salt.hex()}${_digest(password, salt).hex()}'

def verify_password(password: str, stored: str | None) -> bool:
  # 저장된 해시가 없거나 모양이 다르면 틀린 것으로 본다. 비교는 시간 차가 드러나지 않게
  try:
    prefix, salt_hex, digest_hex = (stored or '').split('$')
  except ValueError:
    return False
  if prefix != PREFIX:
    return False
  return hmac.compare_digest(_digest(password, bytes.fromhex(salt_hex)).hex(), digest_hex)

if __name__ == '__main__':
  first = getpass.getpass('비밀번호: ')
  if first != getpass.getpass('한 번 더: '):
    raise SystemExit('두 비밀번호가 다릅니다')
  if len(first) < 8:
    raise SystemExit('비밀번호는 8자 이상으로 해 주세요')
  print('backend/.env에 넣을 값 (ADMIN_PASSWORD_HASH= 또는 GUEST_PASSWORD_HASH= 뒤에):')
  print(hash_password(first))
