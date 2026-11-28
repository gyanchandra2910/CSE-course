#include <iostream>
#include <string>

using namespace std;

class Student {
    private:
        static int studentCount;
        int id;
    protected:
        string fname;
        string lname;

    public:
        Student(string = "", string = "", bool = false);
        friend ostream& operator<<(ostream&, Student&);
        ~Student();
};

class Graduate : public Student {
    private:
        static int graduateCount;
        int id;
    protected:
        string degree;
        
    public:
        Graduate(string = "", string = "", string = "");
        friend ostream& operator<<(ostream&, Graduate&);
        ~Graduate();
};