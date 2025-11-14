# Sample code to test the analyzer

def add(a,b):
    return a+b

class Sample:
    def __init__(self,x):
        self.x=x

    def compute(self,n):
        total = 0
        for i in range(n):
            if i % 2 == 0:
                total += i
            else:
                total -= i
        return total

x=10
print(add(x,20))
