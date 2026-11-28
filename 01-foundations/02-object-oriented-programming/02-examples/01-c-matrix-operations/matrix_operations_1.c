#include <stdio.h>
#include <stdlib.h>
#include"mat.h"
#define max 50

void getCofactor(int matrix[max][max],int temp[max][max],int p,int q,int n) 
{
    	int i=0,j=0;
    	for (int row=0;row<n;row++) 
    	{
        	for (int col=0;col<n;col++) 
        	{
            		if (row!=p&&col!=q) 
            		{
                		temp[i][j++] = matrix[row][col];
                		if (j==n-1) 
                		{
                    			j=0;
                    			i++;
                		}
            		}
        	}
    	}
}

int determinant(int matrix[max][max], int n) 
{
    	int det=0;
    	if (n==1) 
    	{
        	return matrix[0][0];
    	}
    	if (n==2) 
    	{
        	return matrix[0][0]*matrix[1][1]-matrix[0][1]*matrix[1][0];
    	}
    	int temp[max][max];
    	int sign=1;
    	for (int f=0;f<n;f++) 
    	{
        	getCofactor(matrix,temp,0,f,n);
        	det+=sign*matrix[0][f]*determinant(temp,n-1);
        	sign=-sign;
    	}
    	return det;
}
