
#include"date_pack.h"
Date::Date(int d, int m, int y) 
{
    if (m >= 1 && m <= 12) 
	{
        mon = m;
        if (d >= 1 && d <= daysInMonth(m, y)) 
		{
            date = d;
            year = y;
        } 
		else 
		{
            cout << "The given date is incorrect" << endl;
            date = 1; // Default date
            mon = 1;
            year = 2000; // Default year
        }
    } 
	else 
	{
        cout << "The given date is incorrect" << endl;
        date = 1; // Default date
        mon = 1;
        year = 2000; // Default year
    }
}

bool Date::isLeapYear(int y) 
{
    return (y % 4 == 0 && (y % 100 != 0 || y % 400 == 0));
}

int Date::daysInMonth(int m, int y) 
{
    switch (m) 
	{
        case 1: case 3: case 5: case 7: case 8: case 10: case 12:
            return 31;
        case 4: case 6: case 9: case 11:
            return 30;
        case 2:
            return isLeapYear(y) ? 29 : 28;
        default:
            return 0; // Invalid month
    }
}

int Date::daysFromStart(int d, int m, int y) 
{
    int count_days = 0;
    for (int yr = 2000; yr < y; ++yr) 
	{
        count_days += isLeapYear(yr) ? 366 : 365;
    }

    for (int mn = 1; mn < m; ++mn) 
	{
        count_days += daysInMonth(mn, y);
    }

    count_days += d - 1;
    return count_days;
}

void Date::day() {
    int days = daysFromStart(date, mon, year);
    int day_of_week = (days % 7 + 6) % 7; // Adjusting to get the correct weekday (0 = Sunday)

    switch (day_of_week) 
	{
        case 0: cout << "Sunday" << endl; break;
        case 1: cout << "Monday" << endl; break;
        case 2: cout << "Tuesday" << endl; break;
        case 3: cout << "Wednesday" << endl; break;
        case 4: cout << "Thursday" << endl; break;
        case 5: cout << "Friday" << endl; break;
        case 6: cout << "Saturday" << endl; break;
    }
}


