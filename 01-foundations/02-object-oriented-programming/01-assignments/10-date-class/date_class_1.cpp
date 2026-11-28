
#include "date_class.h"

int main()
{
    Date date(30, 12, 2024);

    cout << "Initial Date: ";
    date.day();

    ++date;
    cout << "After pre-increment: ";
    date.day();

    date.setIncrementValue(5);
    date++;
    cout << "After post-increment by 5 days: ";
    date.day();

    return 0;
}
