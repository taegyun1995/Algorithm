def solve():
    while True:
        num = input().strip()

        if num == "0":
            break

        total = 0
        for n in num:
            if n == "1":
                total += 2
            elif n == "0":
                total += 4
            else:
                total += 3

        # TODO: 숫자 사이 여백과 양쪽 경계 여백을 더하기
        print(total)


if __name__ == "__main__":
    solve()
