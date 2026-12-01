nums = list(map(int, input().split()))

# Подсчёт частот
freq = {}
for x in nums:
    freq[x] = freq.get(x, 0) + 1

# Максимальная частота
max_freq = max(freq.values())

# Первое число с максимальной частотой
for x in nums:
    if freq[x] == max_freq:
        print(x)
        break