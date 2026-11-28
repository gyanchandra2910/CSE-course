#include"time_package.h"
int main()
{
	int a,b,c;
	cout<<"Enter hour in 24 hour format"<<endl;
	cin>>a;
	cout<<"Enter minute in 24 hour format"<<endl;
	cin>>b;
	cout<<"Enter second in 24 hour format"<<endl;
	cin>>c;
	
	Time t1(a,b,c);
	t1.convert();
	
	return 0;
}	
	
