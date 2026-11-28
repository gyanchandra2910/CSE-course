#include"mat.h"
#include <stdio.h>
#include <stdlib.h>

void inv(int size)
{
    	int i, j, k;
   	double **a = (double **)malloc(size * sizeof(double *));
    	double **b = (double **)malloc(size * sizeof(double *));
    	for (i = 0; i < size; i++) 
    	{
        	a[i] = (double *)malloc(size * sizeof(double));
        	b[i] = (double *)malloc(size * sizeof(double));
    	}
    	printf("Enter elements of matrix:\n");
    	for (i = 0; i < size; i++) 
    	{
        	for (j = 0; j < size; j++) 
        	{
            		scanf("%lf", &a[i][j]);
        	}
    	}
	for (i = 0; i < size; i++) 
	{
        	for (j = 0; j < size; j++) 
        	{
            		b[i][j] = (i == j) ? 1.0 : 0.0;
        	}
    	}
    	for (i = 0; i < size; i++) 
    	{
       		if (a[i][i] == 0) 
       		{
            		printf("Matrix is singular hence cannot be inverted.\n");
            		for (int m = 0; m < size; m++) 
            		{
                		free(a[m]);
                		free(b[m]);
            		}
            		free(a);
            		free(b);
            		return;
        	}
		double pivot = a[i][i];
        	for (j = 0; j < size; j++) 
        	{
            		a[i][j] /= pivot;
            		b[i][j] /= pivot;
        	}
        	for (j = 0; j < size; j++) 
        	{
            		if (i != j) 
            		{
                		double factor = a[j][i];
                		for (k = 0; k < size; k++) 
                		{
                    			a[j][k] -= a[i][k] * factor;
                    			b[j][k] -= b[i][k] * factor;
                		}
            		}
        	}
    	}

    
    	printf("Inverse of the matrix:\n");
    	for (i = 0; i < size; i++) 
    	{
        	for (j = 0; j < size; j++) 
        	{
            		printf("%lf ", b[i][j]);
        	}
        	printf("\n");
    	}

    	for (i = 0; i < size; i++) 
    	{
        	free(a[i]);
        	free(b[i]);
    	}
    	free(a);
    	free(b);
}
