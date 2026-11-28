#include "employee_class.h"

using namespace std;

int main()
{
    Employee employee;
    Date hireDate(29, 10, 2003);

    employee.printEmp("Gyan", 53, hireDate);

    employee.display();

    return 0;
}
