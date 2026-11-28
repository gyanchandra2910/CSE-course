#include"mat.h"

void sub(int row,int col)
{
	int matrix1[row][col], matrix2[row][col], result[row][col];
	printf("Enter elements of matrix 1:\n");
	for (int i = 0; i < row; i++)
	{
		for (int j = 0; j < col; j++) 
		{
			scanf("%d", &matrix1[i][j]);
        	}
	}
	printf("Enter elements of matrix 2:\n");
	for (int i = 0; i < row; i++) 
	{
		for (int j = 0; j < col; j++) 
        	{
            		scanf("%d", &matrix2[i][j]);
        	}
    	}

        for (int i = 0; i < row; i++) 
        {
        	for (int j = 0; j < col; j++) 
        	{
            		result[i][j] = matrix1[i][j] - matrix2[i][j];
        	}
    	}
	printf("Resultant matrix:\n");
    	for (int i = 0; i < row; i++) 
    	{
        	for (int j = 0; j < col; j++) 
        	{
       			printf("%d ", result[i][j]);
        	}
        printf("\n");
	}
}	

