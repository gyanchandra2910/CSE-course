#include "matrix_class.h"

int main() 
{
    Matrix mat;

    int p, q, r, s;
    cout << "Enter the dimensions for Matrix 1 (rows and columns): ";
    cin >> p >> q;
    cout << "Enter the dimensions for Matrix 2 (rows and columns): ";
    cin >> r >> s;

    mat.input(p, q, r, s);

    mat.show();

    mat.add();

    mat.sub();

    mat.mul();

    cout << "Transpose of Matrix 1:\n";
    mat.transpose();

    if (p == q) 
    {
        cout << "Inverse of Matrix 1:\n";
        mat.inverse();
    } 
    else 
    {
        cout << "Matrix 1 is not square, so inverse cannot be computed.\n";
    }

    return 0;
}
