#include "matrix_class.h"

 void Matrix::operator++()
 {
 	for(int i = 0; i < row; i++)
 	{
 		for(int j = 0; j < col; j++)
 		{
 			++mat[i][j];
 		}
 	}		
}

 void Matrix::operator++(int)
 {
 	for(int i = 0; i < row; i++)
 	{
 		for(int j = 0; j < col; j++)
 		{
 			mat[i][j]++;
 		}
 	}		
}

void Matrix::operator--()
{
 	for(int i = 0; i < row; i++)
 	{
 		for(int j = 0; j < col; j++)
 		{
 			--mat[i][j];
 		}
 	}		
}

void Matrix::operator--(int)
{
 	for(int i = 0; i < row; i++)
 	{
 		for(int j = 0; j < col; j++)
 		{
 			mat[i][j]--;
 		}
 	}		
}


Matrix::Matrix()
{
    // Initialize matrices to zero
    row = 0;
    col = 0;

    for (int i = 0; i < 50; ++i)
    {
        for (int j = 0; j < 50; ++j)
        {
            mat[i][j] = 0;
        }
    }
}

Matrix::Matrix(const Matrix &obj)
{

    row = obj.row;
    col = obj.col;

    for (int i = 0; i < row; i++)
    {
        for (int j = 0; j < col; j++)
        {
            mat[i][j] = obj.mat[i][j];
        }
    }
    cout << "Copy constructor called" << endl;
}

Matrix::~Matrix()
{
    cout << "Destructor was called" << endl;
}
// Input function
istream &operator>>(istream &lhs, Matrix &obj)
{
    cout << "Enter no of rows" << endl;
    lhs >> obj.row;
    cout << "Enter no of columns" << endl;
    lhs >> obj.col;

    for (int i = 0; i < obj.row; i++)
    {
        for (int j = 0; j < obj.col; j++)
        {
            cout << "Enter element at index (" << i << "," << j << "): ";
            lhs >> obj.mat[i][j];
        }
    }

    return lhs;
}

// Show matrices
ostream &operator<<(ostream &lhs, const Matrix &obj)
{
    for (int i = 0; i < obj.row; i++)
    {
        for (int j = 0; j < obj.col; j++)
        {
            lhs << obj.mat[i][j] << "\t";
        }
        lhs << endl;
    }
    return lhs;
}

// Addition
Matrix Matrix ::operator+(const Matrix &rhs)
{
    if (row == rhs.row && col == rhs.col)
    {
        cout << "Matrix addition possible\n";
        Matrix temp;
        temp.col = col;
        temp.row = row;
        for (int i = 0; i < row; i++)
        {
            for (int j = 0; j < col; j++)
            {
                temp.mat[i][j] = mat[i][j] + rhs.mat[i][j];
            }
        }
        return temp;
    }
    else
    {
        cout << "Matrix addition not possible\n";
         return Matrix();
    }
}

// Subtraction
Matrix Matrix::operator-(const Matrix &rhs)
{
    if (row == rhs.row && col == rhs.col)
    {
        cout << "Matrix subtraction possible\n";
        Matrix temp;
        temp.col = col;
        temp.row = row;
        for (int i = 0; i < row; i++)
        {
            for (int j = 0; j < col; j++)
            {
                temp.mat[i][j] = mat[i][j] - rhs.mat[i][j];
            }
        }
        return temp;
    }
    else
    {
        cout << "Matrix subtraction not possible\n";
         return Matrix();
    }
}

Matrix Matrix::operator*(const Matrix &rhs)
{
    if (col == rhs.row)
    {
        cout << "Matrix multiplication possible\n";
        Matrix temp;
        temp.row = row;
        temp.col = rhs.col;
        for (int i = 0; i < row; i++)
        {
            for (int j = 0; j < rhs.col; j++)
            {
                int sum = 0;
                for (int k = 0; k < col; k++)
                {
                    sum += mat[i][k] * rhs.mat[k][j];
                }
                temp.mat[i][j] = sum;
            }
        }
        return temp;
    }
    else
    {
        cout << "Matrix multiplication not possible\n";
        return Matrix();
    }
}

Matrix &Matrix ::operator=(const Matrix &rhs)
{
    row = rhs.row;
    col = rhs.col;

    for (int i = 0; i < row; i++)
    {
        for (int j = 0; j < col; j++)
        {
            mat[i][j] = rhs.mat[i][j];
        }
    }
    return *this;
}



int* Matrix::operator[](int index) {
    return mat[index];
}

const int* Matrix::operator[](int index) const {
    return mat[index];
}
