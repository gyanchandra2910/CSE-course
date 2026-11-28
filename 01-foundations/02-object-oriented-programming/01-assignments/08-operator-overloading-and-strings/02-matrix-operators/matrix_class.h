#include <iostream>

using namespace std;

class Matrix
{
    friend istream &operator>>(istream &lhs, Matrix &obj);
    friend ostream &operator<<(ostream &lhs, const Matrix &obj);

private:
    int row;
    int col;
    int mat[50][50];

public:
    Matrix();
    Matrix(const Matrix &obj);
    ~Matrix();

    Matrix operator+(const Matrix &rhs);
    Matrix operator-(const Matrix &rhs);
    Matrix operator*(const Matrix &rhs);
    Matrix &operator=(const Matrix &rhs);
    void operator++();
    void operator++(int);
    void operator--();
    void operator--(int);
    

    int* operator[](int index);
    const int* operator[](int index) const;

};
