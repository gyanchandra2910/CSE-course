#include"mat.h"

void mult(int aRow,int aCol,int bRow,int bCol)
{
	if (aCol!=bRow)
	{
        	printf("Matrix multiplication is not defined\n");    	
        	return ;  
    	}
	int matrix1[aRow][aCol], matrix2[bRow][bCol], result[aRow][bCol];
	printf("Enter elements of matrix A:\n");
	for (int i = 0; i < aRow; i++) 
	{
		for (int j = 0; j < bCol; j++) 
        	{
			scanf("%d", &matrix1[i][j]);  
        	}
   	}
	printf("Enter elements of matrix B:\n");
	for (int i = 0; i < bRow; i++)
	{
		for (int j = 0; j < bCol; j++) 
		{
			scanf("%d", &matrix2[i][j]);
        	}
    	}
	for (int i = 0; i < aRow; i++) 
	{
		for (int j = 0; j < bCol; j++) 
		{
			result[i][j] = 0;
			for (int k = 0; k < aCol; k++) 
			{
			result[i][j] += matrix1[i][k] * matrix2[k][j];
			}
		}
	}
	printf("Resultant matrix:\n");
	for (int i = 0; i < aRow; i++)
	{
		for (int j = 0; j < bCol; j++) 
		{
			printf("%d ", result[i][j]);
       		}
        printf("\n");
	}
}
