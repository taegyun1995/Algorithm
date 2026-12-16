import sys


def solve():
    while True:
        line = input()
        if line == "#":
            break

        count = 0
        for char in line:
            if char in "aeiouAEIOU":
                count += 1

        print(count)

if __name__ == "__main__":
    solve()
