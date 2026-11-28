#include <iostream>
using namespace std;

template <class T1>
void sorting(T1 arr[], int size)
{
    for (int i = 0; i < size - 1; i++)
    {
        for (int j = 0; j < size - i - 1; j++)
        {
            if (arr[j] > arr[j + 1])
            {
                T1 temp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = temp;
            }
        }
    }
}

template <class T1>
void output(T1 arr[], int size)
{
    for (int i = 0; i < size; i++)
        cout << arr[i] << "\t";
}

template <class T1>
void input(T1 arr[], int size)
{
    cout << "Enter the elements to sort in array" << endl;

    for (int i = 0; i < size; i++)
        cin >> arr[i];
}
int main()
{
    int x, n;
    cout << "Enter size of array" << endl;
    cin >> n;

    cout << "What type of data you want to sort using template function \n";
    cout << "1. Press 1 for int datatype \n";
    cout << "2. Press 2 for float datatype\n";
    cout << "3. Press 3 for char datatype\n";
    cin >> x;
    switch (x)
    {
    case 1:
    {
        int arr[n];
        input(arr, n);
        sorting(arr, n);
        output(arr, n);
    }
    break;
    case 2:
    {
        float arr[n];
        input(arr, n);
        sorting(arr, n);
        output(arr, n);
    }
    break;
    case 3:
    {
        char arr[n];
        input(arr, n);
        sorting(arr, n);
        output(arr, n);
    }
    break;
    }
    return 0;
}