#include "date_class.h"
#include <string>

using namespace std;

class Employee
{
private:
	string sname;
	int id;
	Date date_of_join;

public:
	void printEmp(const string &s1, int id1, Date &doj);
	void display() const;
};
