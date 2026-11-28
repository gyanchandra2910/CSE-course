#include <iostream>
using namespace std;

class Date {
private:
    int date, mon, year;

public:
    Date(int d, int m, int y);
    void day();

private:
    bool isLeapYear(int y);
    int daysInMonth(int m, int y);
    int daysFromStart(int d, int m, int y);
};