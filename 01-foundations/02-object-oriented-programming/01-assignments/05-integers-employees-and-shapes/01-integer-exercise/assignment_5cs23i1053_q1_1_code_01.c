//Test drive the effect of call by value and call by reference with an example such as swapping of two variable

#include<stdio.h>

void swapByValue(int a, int b)
{
	int temp=a;
	a=b;
	b=temp;
	printf("Inside swapByValue function the values are:\n");
	printf("a=%d b=%d\n",a,b);
}

void swapByReference(int *a, int *b)
{
	int temp=(*a);
	(*a)=(*b);
	(*b)=temp;
	printf("Inside swapByReference function the values are:\n");
	printf("a=%d b=%d\n",(*a),(*b));
}	
void main()
{
	int a,b;
	printf("Enter the two numbers to swap\n");
	scanf("%d",&a);
	scanf("%d",&b);
	
	printf("Calling swapByValue function\n");
	swapByValue(a,b);
	printf("Inside main function the values are:\n");
	printf("a=%d b=%d\n",a,b);
	
	printf("Calling swapByReference function\n");
	swapByReference(&a,&b);
	printf("Inside main function the values are:\n");
	printf("a=%d b=%d\n",a,b);
}	
