#include <iostream>
using namespace std;

class IntArray
{
	friend istream &operator>>(istream &lhs, IntArray &arr);
	friend ostream &operator<<(ostream &lhs, const IntArray &arr);

private:
	int *arr;
	int size;

public:
	IntArray();
	IntArray(int);
	IntArray(const IntArray &obj);

	IntArray &operator=(const IntArray &rhs);
	bool operator==(const IntArray &rhs);
	bool operator!=(const IntArray &rhs);

	int &operator[](int index)
	{
		return arr[index];
	}

	const int &operator[](int index) const
	{
		return arr[index];
	}

	~IntArray();
};
