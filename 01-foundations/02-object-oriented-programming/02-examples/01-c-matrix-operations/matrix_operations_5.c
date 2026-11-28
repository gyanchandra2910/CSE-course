#include<stdlib.h>
#include<stdio.h>
#include"mat.h"

int main()
{
	int a,b;
	int row,col,size;
	int aRow,aCol,bRow,bCol;
	while(1)
	{
	printf("1.Single matrix operations\n");
	printf("2.Double matrix operations\n");
	printf("3.Exit\n");
	scanf("%d",&a);
	switch (a)
	{
		case 1:  
		printf("1.Transpose\n");
		printf("2.Inverse\n");
		printf("3.Determinant\n");
		printf("4.previous menu\n");
		scanf("%d",&b);
		switch(b)
		{
			case 1:printf("Enter the no of Rows:\n");
			scanf("%d",&row);
			printf("Enter the no of Columns:\n");
			scanf("%d",&col);
			trans(row,col);
			break;
			case 2:printf("Enter the size of the square matrix:\n");
			scanf("%d",&size);
			inv(size);
			break;
			case 3:
    			printf("Enter the size of the matrix:");
				int matrix[50][50];
    			scanf("%d", &size);
			if (size>100) 
			{
				printf("Matrix size is greater than allowed size.\n");
			}
			printf("Enter the elements in the matrix:\n");
    			for (int i=0;i<size;i++) 
    			{
        			for (int j=0;j<size;j++) 
        			{
            				scanf("%d",&matrix[i][j]);
        			}
    			}
    			int result=determinant(matrix,size);
    			printf("The determinant is: %d\n", result);
    			break;
    			case 4:
    			break;
		}
		break;
		case 2:
		printf("1.Addition\n");
		printf("2.Subtraction\n");
		printf("3. Multiplication\n");
		printf("4.previous menu");
		scanf("%d",&b);
		switch(b)
		{
			case 1:
			printf("Enter the no of Rows in the matrices:\n");
			scanf("%d",&row);
			printf("Enter the no of Columns in the matrices:\n");
			scanf("%d",&col);
			add(row,col);
			break;
			case 2:
			printf("Enter the no of Rows in the matrices:\n");
			scanf("%d",&row);
			printf("Enter the no of Columns in the matrices:\n");
			scanf("%d",&col);
			sub(row,col);
			break;
			case 3:
			printf("Enter the no of rows in the first matrix:\n");
			scanf("%d",&aRow);
			printf("Enter the no of colums in the first matrix:\n");
			scanf("%d",&aCol);
			printf("Enter the no of rows in the second matrix:\n");
			scanf("%d",&bRow);
			printf("Enter the no of columns in the second matrix:\n");
			scanf("%d",&bCol);
			mult(aRow,aCol,bRow,bCol);
			break;
			case 4:
			break;
		}
		break;
		case 3: exit(0);
	}
	}
}
