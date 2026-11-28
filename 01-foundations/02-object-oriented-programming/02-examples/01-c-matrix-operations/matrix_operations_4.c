#include"mat.h"

void trans(int row,int col)
{
	int matrix[row][col], transpose[col][row];
	printf("Enter elements of the matrix:\n");
	for (int i = 0; i < row; i++) 
	{
        	for (int j = 0; j < col; j++) 
        	{
            		scanf("%d", &matrix[i][j]);
        	}
    	}
	for (int i = 0; i < row; i++) 
	{
        	for (int j = 0; j < col; j++) 
        	{
            		transpose[j][i] = matrix[i][j];
        	}
    	}
	printf("Transposed matrix:\n");
    	for (int i = 0; i < col; i++)
    	{
        	for (int j = 0; j < row; j++) 
        	{
            		printf("%d ", transpose[i][j]);
        	}
        printf("\n");
    	}
}
