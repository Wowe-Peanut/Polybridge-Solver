import math
import numpy as np




M = 28
N = 10
max_len = 2.02 # upper bound for polybridge wood 

res=4
M *= res
N *= res
max_len *= res

max_len_sqr = max_len**2

total = 0
for i in range(M):
    for j in range(N):
        for i2 in range(i, M):
            for j2 in range(j, N):
                
                if i == i2 and j == j2:
                    continue

                if (i2-i)**2 + (j2-j)**2 <= max_len_sqr:
                    total += 1

print(total)





