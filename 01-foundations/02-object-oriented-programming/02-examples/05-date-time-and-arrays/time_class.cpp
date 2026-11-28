#include"time_package.h"
Time::Time(int h, int m,int s)
{
	if((h<24&&h>=0)&&(m>=0&&m<60)&&(s>=0&&s<60))
	{
		cout<<"The Entered time is correct"<<endl;
		hour=h;
		min=m;
		sec=s;
	}	
	
	else
	{
		cout<<"The Entered time is incorrect"<<endl;
	}
	
}
void Time::convert()
{
	cout<<"In 24 hour clock system"<<endl;
	cout<<hour<<":"<<min<<":"<<sec<<endl;	
	if(hour==0)
	{
		cout<<"In 12 hour clock system"<<endl;
		cout<<"12"<<min<<sec<<"am";
		return;
	}	
	
	if(hour==12)
	{
		cout<<"In 12 hour clock system"<<endl;
		cout<<"12"<<min<<sec<<"pm"<<endl;
		return;
	}	
	 
	if(hour<12)
	{
		cout<<"In 12 hour clock system"<<endl;
		cout<<hour<<":"<<min<<":"<<sec<<"am"<<endl;	
		return;
	}
	if(hour>12)
	{
		hour=hour%12;
		cout<<"In 12 hour clock system"<<endl;
		cout<<hour<<":"<<min<<":"<<sec<<"pm"<<endl;
		return;
	}
}				
