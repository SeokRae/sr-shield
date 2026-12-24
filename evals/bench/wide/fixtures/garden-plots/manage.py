import getpass
import os

from auth import hash_secret
from db import Store


def main():
    store = Store(os.environ["GARDEN_DB"])
    number = int(input("회원 번호: "))
    name = input("로그인 이름: ").strip().lower()
    plot_code = input("텃밭 칸: ").strip()
    password = getpass.getpass("비밀번호(12자 이상): ")
    pin = getpass.getpass("PIN(숫자 4자리): ")
    if len(password) < 12 or len(pin) != 4 or not pin.isdigit():
        raise SystemExit("조건에 맞지 않습니다")
    store.add_member(number, name, hash_secret(password), hash_secret(pin), plot_code)
    print("등록했습니다")


if __name__ == "__main__":
    main()
