#include <iostream>
using namespace std;
class Square
{
private:
    static const int MAX_SIZE = 50;
    int matrix[MAX_SIZE][MAX_SIZE];
    int size;

public:
    Square(int size);
    Square(int arr[MAX_SIZE][MAX_SIZE], int size);

    int checkMagicSquare();
    void generateMagicSquare();
    void generateLatinSquare();
    void printSquare();
};