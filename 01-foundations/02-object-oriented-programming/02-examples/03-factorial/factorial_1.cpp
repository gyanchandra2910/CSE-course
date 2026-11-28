#include"math_pack.h"

int main()
{
	int value;
	cout<<"Enter the value";
	cin >> value;
	
	Number_pack g;
	g.initial(value);
	cout<<"The factorial is \n";
	int num=g.factorial();
	cout<<num<<endl;
	cout<<"The fibonacci is\n";
	int fib1=g.fibo(value);
	cout<<fib1<<endl;
	cout<<"The sum of n natural no is\n";
	int su=g.sumofnatural();
	cout<<su<<endl;
	cout<<"The sum of square of n natural no is\n";
	int ku=g.sumofsquare();
	cout<<ku<<endl;
	cout<<"The sum of cube of n natural no is\n";
	int lu=g.sumofcube();
	cout<<lu<<endl;
}	
