#include <iostream>
using namespace std;

class Date
{
private:
    int date, mon, year;
    int incrementValue = 1; 

public:
    Date(int d, int m, int y);
    void day();
    Date& operator++();     
    Date operator++(int);   
    void setIncrementValue(int n); 

private:
    bool isLeapYear(int y);
    int daysInMonth(int m, int y);
    int daysFromStart(int d, int m, int y);
    void addOneDay();
    void addNDays(int n); 
};


