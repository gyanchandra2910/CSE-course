#include <iostream>

using namespace std;

class Matrix 
{
private:
    int p, q, r, s; // Dimensions
    int arr1[10][10]; // Matrix 1
    int arr2[10][10]; // Matrix 2
    int arr3[10][10]; // Matrix for results

public:
    Matrix();

    void input(int a, int b, int c, int d);
    
    void show() const;

    void add();
    void sub();
    void mul();
    void transpose();
    void showTranspose();
    void inverse();
    
    int determinant(int a[10][10], int n);
    void getCofactor(int a[10][10], int temp[10][10], int p, int q, int n);
    void adjugate(int a[10][10], int adj[10][10], int n);
};

