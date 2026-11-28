#include"Number.h"
using namespace std;

int main()
{
   int no1,no2,no3;
   cout<<"Enter three numbers"<<endl;
   cin>>no1>>no2>>no3;

   Number n(no1,no2,no3),n2;
   cout<<"Before increment"<<endl;
   n.display();
   n++;
   ++n;
   cout<<"After increment"<<endl;
   n.display();
   n2=n++ + ++n;
   cout<<"After increment and assiging to new object"<<endl;
   n2.display();

   return 0;
}