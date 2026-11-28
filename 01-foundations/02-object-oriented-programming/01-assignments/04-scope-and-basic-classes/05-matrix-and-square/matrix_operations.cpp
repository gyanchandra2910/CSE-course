#include "square_class.h"
Square::Square(int arr[50][50], int size1)
{
    size = size1;
    for (int i = 0; i < size; i++)
    {
        for (int j = 0; j < size; j++)
            matrix[i][j] = arr[i][j];
    }
}

Square::Square(int size2)
{
    size = size2;
    for (int i = 0; i < size; i++)
    {
        for (int j = 0; j < size; j++)
            matrix[i][j] = 0;
    }
}

void Square::printSquare()
{
    for (int i = 0; i < size; i++)
    {
        for (int j = 0; j < size; j++)
        {
            cout << matrix[i][j] << "\t";
        }
        cout << endl;
    }
}

int Square::checkMagicSquare()
{
    int i, j, check = 0, sum, checkSum = 0; // checkSum can be also = (n((n*n)+1))/2
    for (i = 0; i < size; i++)
    {
        sum = 0;
        for (j = 0; j < size; j++)
            sum += matrix[i][j];
        if (checkSum == 0)
            checkSum = sum;
        else if (checkSum != sum)
        {
            return 0;
        }
    }

    for (i = 0; i < size; i++)
    {
        sum = 0;
        for (j = 0; j < size; j++)
            sum += matrix[j][i];

        if (checkSum != sum)
        {
            return 0;
        }
    }
    sum = 0;
    for (i = 0; i < size; i++)
    {
        sum += matrix[i][i];
    }
    if (sum != checkSum)
        return 0;

    sum = 0;
    for (i = 0; i < size; i++)
    {
        sum += matrix[i][size - i - 1];
    }
    if (sum != checkSum)
        return 0;

    return 1;
}

void Square::generateMagicSquare()
{
    if (size % 2 == 0)
    {
        cout << "Size of matrix must be odd" << endl;
        return;
    }
    int n = size;
    int row = 0;
    int col = n / 2;

    for (int i = 1; i <= n * n; ++i)
    {
        matrix[row][col] = i;

        // Calculate the next position
        int newRow = (row - 1 + n) % n;
        int newCol = (col + 1) % n;

        // If the cell is already occupied, move down one cell
        if (matrix[newRow][newCol] != 0)
        {
            row = (row + 1) % n;
        }
        else
        {
            row = newRow;
            col = newCol;
        }
    }
}

void Square::generateLatinSquare()
{
    int n = size;
    for (int i = 0; i < n; i++)
    {
        for (int j = 0; j < n; j++)
        {
            matrix[i][j] = (i + j) % n + 1;
        }
    }
}

/*void Square::generateMagicSquare()
{
int i, row, col, n = size;
for (int i = 1; i <= size * size; i++)
{

    if (i == 1)
    {
        row = n / 2;
        col = n - 1;
        matrix[row][col] = i;
        row = row - 1;
        col = col + 1;
    }
    if ((matrix[row][col] == 0))
    {

        if (row != (-1) && col != n)
        {
            matrix[row][col] = i;
            row = row - 1;
            col = col + 1;
        }
        else if (row == (-1) && col == n)
        {
            row = 0;
            col = n - 2;
            matrix[row][col] = i;
            row = row - 1;
            col = col + 1;
        }
    }
    else
    {
        row = row + 1;
        col = col - 2;
    }
}
*/
