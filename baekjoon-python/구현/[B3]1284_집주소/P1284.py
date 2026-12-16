def solve():
    while True:
        num = input().strip()

        if num == "0":
            break

        sum = 0
        for n in num:
            if n == "1":
                sum += 4
            elif n == "0":
                sum += 6
            else:
                sum += 3
        print(sum)


if __name__ == "__main__":
    solve()
