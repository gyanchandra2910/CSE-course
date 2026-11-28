#include"adams.h"

int square(int n)
{
	return n*n;		
}
	
int reverse(int n)
{
	int temp = n,digit, newN = 0;
	
	while(temp > 0)
	{
		digit = temp % 10;
		newN = newN*10 + digit;
		temp = temp/10;
	}
	return newN;			
}		

bool checkAdams(int n)
{
	if(n < 0)
	return false;
	
	int existingSquare = square(n);
	
	int newNo = reverse(n);
	int newSquare = square(newNo);
	int resultantSquare=reverse(newSquare);
	
	if(existingSquare ==  resultantSquare)
	return true;
	else
	return false;
}

void generateAdams(int start, int end)
{
	for(int i = start;i <= end;i++)
	{
		bool k = checkAdams(i);
		if(k == true)
		cout << i << "\t";
	}
	cout << endl;
}		
