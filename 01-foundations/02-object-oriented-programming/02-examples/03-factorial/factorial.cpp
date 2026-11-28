#include"math_pack.h"

void Number_pack::initial(int value)
{
	if(value>=0)
	 n=value;
	else
	printf("Entered no is negative");
}	
int Number_pack::factorial()
{
	int fact=1;
	if(n==0)
	return 1;
	else
	{
		for(int i=1;i<=n;i++)
		{
			fact=fact*i;
		}
		return fact;
	}
}

int Number_pack::fibo(int n)
{
	if(n==0)
		return 0;
	if(n==1)
	return 1;
	else
	return Number_pack::fibo(n-1)+Number_pack::fibo(n-2);
}
int Number_pack::sumofnatural()
{
	return n*(n+1)/2;
}
int Number_pack::sumofsquare()
{
	int sum=0;
	for(int i=1;i<=n;i++)	
	{
		sum=sum+(i*i);
	}
	return sum;
}
int Number_pack::sumofcube()
{
	int sum=0;
	for(int i=1;i<=n;i++)	
	{
		sum=sum+(i*i*i);
	}
	return sum;
}								
