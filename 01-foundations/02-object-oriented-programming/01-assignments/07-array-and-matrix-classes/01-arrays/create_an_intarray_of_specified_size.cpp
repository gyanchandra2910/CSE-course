#include "int_array_class.h"

int main()
{
	int size;

	cout << "Enter the size of array" << endl;
	cin >> size;
	IntArray arr1(size); // Create an IntArray of specified size

	cout << "Enter the elements" << endl;
	cin >> arr1;								  // Read elements into arr1
	cout << "The elements are: " << arr1 << endl; // Output arr1

	IntArray arr2(arr1);					  // Copy constructor
	cout << "Copied array: " << arr2 << endl; // Output copied array

	cout << "Enter the size of array to assign to another" << endl;
	cin >> size;
	IntArray arr3(size); // Create another IntArray
	cout << "Enter the array to assign to another" << endl;
	cin >> arr3; // Read elements into arr3

	IntArray arr4;																  // Create an empty IntArray
	arr4 = arr3;																  // Use assignment operator
	cout << "After assigning it to another array the array is: " << arr4 << endl; // Output arr4

	cout << "Enter the two arrays to check if they are equal" << endl;
	cout << "Enter size 1" << endl;
	cin >> size;
	IntArray arr5(size); // Create another IntArray
	cout << "Enter elements for first array:" << endl;
	cin >> arr5; // Read elements into arr5

	cout << "Enter size 2" << endl;
	int size2;
	cin >> size2;
	IntArray arr6(size2); // Create another IntArray
	cout << "Enter elements for second array:" << endl;
	cin >> arr6; // Read elements into arr6

	if (arr5 == arr6)
	{
		cout << "The given arrays are the same" << endl;
	}
	else
	{
		cout << "The given arrays are not the same" << endl;
	}

	cout << "Enter the two arrays to check if they are not equal" << endl;
	cout << "Enter size 1" << endl;
	cin >> size;
	IntArray arr7(size); // Create another IntArray
	cout << "Enter elements for the first array:" << endl;
	cin >> arr7; // Read elements into arr7

	cout << "Enter size 2" << endl;
	cin >> size2;
	IntArray arr8(size2); // Create another IntArray
	cout << "Enter elements for the second array:" << endl;
	cin >> arr8; // Read elements into arr8

	if (arr7 != arr8)
	{
		cout << "The given arrays are not the same" << endl;
	}
	else
	{
		cout << "The given arrays are the same" << endl;
	}

	return 0; // End of program
}