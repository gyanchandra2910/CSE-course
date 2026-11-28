#include "employee_class.h"

void Employee::printEmp(const string &s1, int id1, Date &doj)
{
    sname = s1;
    id = id1;
    date_of_join = doj;
}

void Employee::display() const
{
    cout << "Employee Name: " << sname << endl;
    cout << "ID: " << id << endl;
    cout << "Date of Joining: ";
    date_of_join.display();
    cout << endl;
}
