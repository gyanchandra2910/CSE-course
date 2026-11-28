#include "square_class.h"
int main()
{
    int n;

    cout << "Enter the size of square for which you want to check" << endl;
    cin >> n;

    if (n >= 2 && n <= 50)
    {
        int arr[50][50];
        for (int i = 0; i < n; i++)
        {
            for (int j = 0; j < n; j++)
                cin >> arr[i][j];
        }

        Square s1(arr, n);

        int isTrue = s1.checkMagicSquare();
        if (isTrue == 1)
            cout << "The given square is a Magic Square" << endl;
        else
            cout << "The given square is not a Magic Square" << endl;
    }
    else
        cout << "Invalid size" << endl;

    // Magic square construction

    int size2;
    cout << "Enter the size of which you want to create the Magic square in odd size" << endl;
    cin >> size2;
    if (size2 >= 2 && size2 <= 50)
    {
        Square s2(size2);
        s2.generateMagicSquare();
        s2.printSquare();
    }
    else
    {
        cout << "Invalid size" << endl;
    }

    int size3;
    cout << "Enter the size of which you want to create the Latin square matrix" << endl;
    cin >> size3;
    if (size3 >= 2 && size3 <= 50)
    {
        Square s3(size3);
        s3.generateLatinSquare();
        s3.printSquare();
    }
    else
    {
        cout << "Invalid size" << endl;
    }
    return 0;
}
