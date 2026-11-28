#include <iostream>
using namespace std;

void sorting(int arr[], int size)
{
    for (int i = 0; i < size - 1; i++)
    {
        for (int j = 0; j < size - i - 1; j++)
        {
            if (arr[j] > arr[j + 1])
            {
                int temp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = temp;
            }
        }
    }
}

void sorting(float arr[], int size)
{
    for (int i = 0; i < size - 1; i++)
    {
        for (int j = 0; j < size - i - 1; j++)
        {
            if (arr[j] > arr[j + 1])
            {
                float temp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = temp;
            }
        }
    }
}

void sorting(char arr[], int size)
{
    for (int i = 0; i < size - 1; i++)
    {
        for (int j = 0; j < size - i - 1; j++)
        {
            if (arr[j] > arr[j + 1])
            {
                char temp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = temp;
            }
        }
    }
}

template <class T>
void output(T arr, int n)
{
    for (int i = 0; i < n; i++)
        cout << arr[i] << "\t";

    cout << endl;
}

int main()
{
    int n;
    cout << "Enter the size of all types of array(int,float,char)" << endl<<"Note : All array sizes will be same"<<endl;
    cin >> n;

    int intArr[n];
    float floatArr[n];
    char charArr[n];

    cout << "Enter the elements in int array" << endl;
    for (int i = 0; i < n; i++)
    {
        cin >> intArr[i];
    }
    sorting(intArr, n);
    cout << "Integer array in sorted order" << endl;
    output(intArr, n);

    cout << "Enter the elements in float array" << endl;
    for (int i = 0; i < n; i++)
    {
        cin >> floatArr[i];
    }
    sorting(floatArr, n);
    cout << "Float array in sorted order" << endl;
    output(floatArr, n);

    cout << "Enter the elements in char array" << endl;
    for (int i = 0; i < n; i++)
    {
        cin >> charArr[i];
    }
    sorting(charArr, n);
    cout << "Char array in sorted order" << endl;
    output(charArr, n);

    return 0;
}