#include "date_class.h"

Date::Date(int d, int m, int y)
{
    year = (y < 0) ? 2024 : y;
    month = (m >= 1 && m <= 12) ? m : 1;

    int arr[13] = {0, 31, (year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)) ? 29 : 28,
                   31, 30, 31, 30, 31, 31, 30, 31, 30, 31};

    day = (d > 0 && d <= arr[month]) ? d : 1;
}

void Date::display() const
{
    cout << (day < 10 ? "0" : "") << day << "/"
         << (month < 10 ? "0" : "") << month << "/"
         << year;
}
