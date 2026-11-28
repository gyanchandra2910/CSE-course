#include "matrix_class.h"
int main()
{
     Matrix mat1, mat2, result;

     // Input first matrix
     cout << "Enter the first matrix:\n";
     cin >> mat1;

     // Input second matrix
     cout << "Enter the second matrix:\n";
     cin >> mat2;

     // Display both matrices
     cout << "First Matrix:\n"
          << mat1;
     cout << "Second Matrix:\n"
          << mat2;

     // Matrix Addition
     result = mat1 + mat2;
     cout << "Result of Addition:\n"
          << result;

     // Matrix Subtraction
     result = mat1 - mat2;
     cout << "Result of Subtraction:\n"
          << result;

     // Matrix Multiplication
     result = mat1 * mat2;
     cout << "Result of Multiplication:\n"
          << result;

     return 0;
}
