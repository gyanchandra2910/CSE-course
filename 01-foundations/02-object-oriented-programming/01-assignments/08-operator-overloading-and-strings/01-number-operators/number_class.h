#include<iostream>
using namespace std;

class Number
{
    private:
        int no1;
        int no2;
        int no3;
        void increment();
    public:

        Number(int n1=0,int n2=0,int n3=0);
        Number& operator ++();
        Number operator ++(int);
        Number operator +(Number&);
        void display()const;
};