import sys

input = sys.stdin.readline


def solve():
    while True:
        vowels = "aeiouAEIOU"

        line = input().rstrip("\n")
        if line == "#":
            break

        count = 0;
        for char in line:
            if char in vowels:
                count += 1

        print(count)

if __name__ == "__main__":
    solve()
