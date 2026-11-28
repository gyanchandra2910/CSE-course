//Test drive the effect of int *a, int * const a, const int *a, const int * const a

#include<stdio.h>

void int_a()
{
	printf("(int *a):a is a pointer whose address and value both can be changed\n");
	int x = 50;
	int y = 60;
	int *a = &x;
	
	printf("Value and address before changing %d \t %p \n",(*a),a);
	
	a = &y;
	printf("Value and address after changing %d \t %p \n",(*a),a);
}	

void int_const_a()
{
	printf("(int * const a):a is a constant pointer pointing to integer\n");
	int x = 50;
	int y = 60;
	int * const a = &x;
	printf("Value and address before changing %d \t %p \n",(*a),a);
	
	//a=&y->This will give error as we are changing the constant address
	*a = 51;
	
	printf("Value and address after changing %d \t %p \n",(*a),a);
}

void constInta()
{
	printf("( const int * a):a is a pointer pointing to constant integer but we can change address\n");	
	int const x = 50;
	int y = 60;
	const int * a = &x;
	printf("Value and address before changing %d \t %p \n",(*a),a);
	a = &y;
	
	//*a = 51;//This will give error as we are changing the constant value
	
	
	
	printf("Value and address after changing %d \t %p \n",(*a),a);
}

void  constIntConst_a()
{
	printf("( const int * const a):a is a constant pointer pointing to constant integer\n");	
	int x = 50;
	int y = 60;
	const int * a = &x;
	
	//a = &y;//This will give error as we are changing the constant address
	
	//*a = 51;//This will give error as we are changing the constant value
	
	printf("Value and address before changing %d \t %p \n",(*a),a);
	
	printf("Value and address after changing %d \t %p \n",(*a),a);
}	
void main()
{
	int_a();
	int_const_a();
	constInta();
	constIntConst_a();
}	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
	
