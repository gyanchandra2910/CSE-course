#include "int_array_class.h"

IntArray::IntArray(int size)
{
	this->size = size;
	arr = new int[size];
	for (int i = 0; i < size; i++)
		arr[i] = 0;
}

IntArray::IntArray()
{
	this->size = 0;
	arr = new int[size];
}

IntArray::IntArray(const IntArray &obj)
{
	size = obj.size;
	arr = new int[size];
	for (int i = 0; i < size; i++)
		arr[i] = obj.arr[i];

	cout << "Copy constructor called" << endl;
}

IntArray::~IntArray()
{
	delete[] arr;
}

IntArray &IntArray::operator=(const IntArray &rhs)
{
	size = rhs.size;
	arr = new int[size];
	for (int i = 0; i < size; i++)
	{
		arr[i] = rhs.arr[i];
	}

	return *this;
}

bool IntArray::operator==(const IntArray &rhs)
{
	if (size != rhs.size)
		return false;

	for (int i = 0; i < size; i++)
	{
		if (arr[i] != rhs.arr[i])
			return false;
	}

	return true;
}

bool IntArray::operator!=(const IntArray &rhs)
{
	if (size != rhs.size)
		return true;
	if (size == rhs.size)
	{
		for (int i = 0; i < size; i++)
		{
			if (arr[i] != rhs.arr[i])
				return true;
		}
	}

	return false;
}

istream &operator>>(istream &lhs, IntArray &a)
{
	for (int i = 0; i < a.size; i++)
	{
		lhs >> a.arr[i];
	}

	return lhs;
}

ostream &operator<<(ostream &lhs, const IntArray &a)
{
	for (int i = 0; i < a.size; i++)
	{
		lhs << a.arr[i] << " ";
	}

	return lhs;
}
