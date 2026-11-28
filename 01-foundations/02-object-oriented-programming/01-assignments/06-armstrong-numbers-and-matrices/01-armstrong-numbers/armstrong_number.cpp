#include"armstrong.h"

bool checkArmstrong(int n)
{
	if(n <= 0)
	return false;
	
	int temp=n,digit,sum = 0;
	int noOfDigit=0;
	int temp1=n;
	while(temp1>0)
	{
		temp1=temp1/10;
		noOfDigit++;
	}
	while(temp > 0)
	{
		digit = temp % 10;
		sum += pow(digit,noOfDigit);
		temp = temp / 10;
	}
	
	if(n == sum)
	return true;
	else 
	return false;
}

void generateArmstrong(int start, int end)
{
	for(int i = start;i <= end;i++)
	{
		bool k = checkArmstrong(i);
		if(k ==	true)
		cout << i << "\t";
	}
}			
