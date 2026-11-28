#include "matrix_class.h"

Matrix::Matrix() 
{
    // Initialize matrices to zero
    for (int i = 0; i < 10; ++i) 
    {
        for (int j = 0; j < 10; ++j) 
        {
            arr1[i][j] = 0;
            arr2[i][j] = 0;
            arr3[i][j] = 0;
        }
    }
}

// Input function
void Matrix::input(int a, int b, int c, int d) 
{
    p = a; q = b; r = c; s = d;

    cout << "Enter matrix 1\n";
    for (int i = 0; i < a; i++) 
    {
        for (int j = 0; j < b; j++) 
        {
            cout << "Enter element at index (" << i << "," << j << "): ";
            cin >> arr1[i][j];
        }
    }

    cout << "Enter matrix 2\n";
    for (int i = 0; i < c; i++) 
    {
        for (int j = 0; j < d; j++) 
        {
            cout << "Enter element at index (" << i << "," << j << "): ";
            cin >> arr2[i][j];
        }
    }
}

// Show matrices
void Matrix::show() const 
{
    cout << "Matrix 1\n";
    for (int i = 0; i < p; i++) 
    {
        for (int j = 0; j < q; j++) 
        {
            cout << arr1[i][j] << "\t";
        }
        cout << endl;
    }

    cout << "Matrix 2\n";
    for (int i = 0; i < r; i++) 
    {
        for (int j = 0; j < s; j++) 
        {
            cout << arr2[i][j] << "\t";
        }
        cout << endl;
    }
    cout << "Matrix result\n";
    for (int i = 0; i < r; i++) 
    {
        for (int j = 0; j < s; j++) 
        {
            cout << arr3[i][j] << "\t";
        }
        cout << endl;
    }
}

// Addition
void Matrix::add() {
    if (p == r && q == s) 
    {
        cout << "Matrix addition possible\n";
        for (int i = 0; i < p; i++) 
        {
            for (int j = 0; j < q; j++) 
            {
                arr3[i][j] = arr1[i][j] + arr2[i][j];
            }
        }
        show(); // Show the result
    } 
    else 
    {
        cout << "Matrix addition not possible\n";
    }
}

// Subtraction
void Matrix::sub() 
{
    if (p == r && q == s) 
    {
        cout << "Matrix subtraction possible\n";
        for (int i = 0; i < p; i++) 
        {
            for (int j = 0; j < q; j++) 
            {
                arr3[i][j] = arr1[i][j] - arr2[i][j];
            }
        }
        show(); 
    } 
    else 
    {
        cout << "Matrix subtraction not possible\n";
    }
}

void Matrix::mul() 
{
    if (q == r) 
    {
        cout << "Matrix multiplication possible\n";
        for (int i = 0; i < p; i++) 
        {
            for (int j = 0; j < s; j++) 
            {
                int sum = 0;
                for (int k = 0; k < q; k++) 
                { 
                    sum += arr1[i][k] * arr2[k][j];
                }
                arr3[i][j] = sum;
            }
        }
        show(); 
    } 
    else 
    {
        cout << "Matrix multiplication not possible\n";
    }
}

// Transpose
void Matrix::transpose() 
{
    if (p > 10 || q > 10) 
    {
        cout << "Matrix too large for fixed size array\n";
        return;
    }
    for (int i = 0; i < q; i++) 
    {
        for (int j = 0; j < p; j++) 
        {
            arr3[i][j] = arr1[j][i];
        }
    }
    showTranspose(); 
}


void Matrix::showTranspose() 
{
    for (int i = 0; i < q; i++) 
    {
        for (int j = 0; j < p; j++) 
        {
            cout << arr3[i][j] << "\t";
        }
        cout << endl;
    }
}

int Matrix::determinant(int a[10][10], int n) 
{
    if (n == 1) return a[0][0];
    if (n == 2) return a[0][0] * a[1][1] - a[0][1] * a[1][0];

    int det = 0;
    int sign = 1;
    int temp[10][10]; 

    for (int f = 0; f < n; f++) 
    {
        getCofactor(a, temp, 0, f, n);
        det += sign * a[0][f] * determinant(temp, n - 1);
        sign = -sign;
    }

    return det;
}

void Matrix::getCofactor(int a[10][10], int temp[10][10], int p, int q, int n)
{
    int i = 0, j = 0;

    for (int row = 0; row < n; row++) 
    {
        for (int col = 0; col < n; col++) 
        {
            if (row != p && col != q) 
            {
                temp[i][j++] = a[row][col];
                if (j == n - 1) 
                {
                    j = 0;
                    i++;
                }
            }
        }
    }
}

void Matrix::adjugate(int a[10][10], int adj[10][10], int n)  
{
    int sign = 1;
    int temp[10][10];

    for (int i = 0; i < n; i++) 
    {
        for (int j = 0; j < n; j++) 
        {
            getCofactor(a, temp, i, j, n);
            sign = ((i + j) % 2 == 0) ? 1 : -1;
            adj[j][i] = sign * determinant(temp, n - 1); // Transpose of Cofactor matrix
        }
    }
}

void Matrix::inverse()
{
    if (p != q) 
    {
        cout << "Matrix is not square, so inverse cannot be computed.\n";
        return;
    }

    int det = determinant(arr1, p);
    if (det == 0) 
    {
        cout << "Matrix is singular, inverse cannot be computed.\n";
        return;
    }

    int adj[10][10];
    adjugate(arr1, adj, p);

    cout << "Inverse of the matrix is:\n";
    for (int i = 0; i < p; i++) 
    {
        for (int j = 0; j < p; j++) 
        {
            cout << adj[i][j] / static_cast<double>(det) << "\t";
        }
        cout << endl;
    }
}
