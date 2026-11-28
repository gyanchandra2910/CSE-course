
#include "number_class.h"

Number::Number(int n1 , int n2 , int n3 )
{
    no1 = n1;
    no2 = n2;
    no3 = n3;
}

Number &Number::operator++()
{
    increment();
    return *this;
}

Number Number::operator++(int)
{
    Number Temp = *this;
    increment();
    return Temp;
}

void Number::increment()
{
    no1 = no1 + 1;
    no2 = no2 + 1;
    no3 = no3 + 1;
}

void Number::display() const
{
    cout << "The numbers are:" << endl;
    cout << "Number 1: " << no1 << endl;
    cout << "Number 2: " << no2 << endl;
    cout << "Number 3: " << no3 << endl;
}

Number Number::operator+(Number &n2)
{
    Number temp;
    temp.no1 = no1 + n2.no1;
    temp.no2 = no2 + n2.no2;
    temp.no3 = no3 + n2.no3;

    return temp;
}