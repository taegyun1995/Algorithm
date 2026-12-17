def solve():
    numbers = list(map(int, input().split()))
    chess = [1, 1, 2, 2, 2, 8]

    answer = []
    for i in range(6):
        answer.append(chess[i] - numbers[i])

    print(*answer)


if __name__ == "__main__":
    solve()
