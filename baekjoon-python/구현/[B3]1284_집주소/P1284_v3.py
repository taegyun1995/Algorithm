def solve():
    while True:
        num = input()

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

        print(total + len(num) + 1)


if __name__ == "__main__":
    solve()
