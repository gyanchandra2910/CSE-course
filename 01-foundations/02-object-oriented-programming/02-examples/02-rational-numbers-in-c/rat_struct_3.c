#include"rational.h"
#include<stdio.h>
int main()
{
	int m=4,n=6,o=8,p=16;
	struct rat c1=construct(m,n);
	struct rat c2=construct(o,p);
	struct rat c3=add(c1,c2);
	struct rat c4=reduce(c3);
	
	printf("addition is %d/%d\n",c4.num,c4.den);
	struct rat c5=subtract(c1,c2);
	struct rat c6=reduce(c5);
	printf("subtraction is %d/%d\n",c6.num,c6.den);
	struct rat c7=product(c1,c2);
	struct rat c8=reduce(c7);
	printf("product is %d/%d\n",c8.num,c8.den);
	struct rat c9=division(c1,c2);
	struct rat c10=reduce(c9);
	printf("division is %d/%d\n",c10.num,c10.den);
}
