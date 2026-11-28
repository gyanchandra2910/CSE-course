
#include <bits/stdc++.h>
using namespace std;

vector<string> getName(string line) 
{
    vector<string> lineVector;
    string temp = "";
    for (int i = 0; i < line.size(); i++) 
    {
        if (line[i] == ',') 
        {
            lineVector.push_back(temp);
            temp = "";
        } 
        else 
        {
            temp += line[i];
        }
    }
    lineVector.push_back(temp);  
    return lineVector;
}

vector<vector<string>> reader() 
{
    fstream file("movie.csv", ios::in);
    vector<vector<string>> movieVector;
    if (!file) 
    {
        cout << "File could not be opened!" << endl;
        return movieVector;
    }

    string line;
    bool isFirstLine = true;  // To skip header
    while (getline(file, line)) 
    {
        if (isFirstLine) 
        {
            isFirstLine = false;
            continue;
        }
        
        vector<string> tempLine = getName(line);
        movieVector.push_back(tempLine);
    }
    file.close();
    return movieVector;
}

int giveCorrAttribute(string s) 
{
    if (s == "movie") return 0;
    if (s == "year") return 1;
    if (s == "director") return 2;
    if (s == "rating") return 3;
    if (s == "language") return 4;
    return -1;  
}

// Helper function to check if a string is a valid number (integer)
bool isValidNumber(const string& str) 
{
    for (char c : str) 
    {
        if (!isdigit(c) && c != '-') {
            return false;
        }
    }
    return true;
}


bool evaluateCondition(const string& columnValue, const string& condition, const string& value) 
{
    if (!isValidNumber(value)) 
    {
        return false;  
    }

    int columnIntValue = stoi(columnValue);  
    int conditionValue = stoi(value); 

    if (condition == "<") 
    {
        return columnIntValue < conditionValue;
    } 
    else if (condition == ">") 
    {
        return columnIntValue > conditionValue;
    } 
    else if (condition == "=") 
    {
        return columnIntValue == conditionValue;
    }

    return false; 
}


int checkInstruction(string &s) 
{
    vector<vector<string>> tableData = reader();
    
    vector<string> input;
    string temp = "";
    for (int i = 0; i < s.size(); i++) 
    {
        if (s[i] == ' ') {
            if (!temp.empty()) 
            {
                input.push_back(temp);
                temp = "";
            }
        } 
        else 
        {
            temp += s[i];
        }
    }
    if (!temp.empty()) 
    input.push_back(temp); 

    if (input.size() < 4) 
    {
        return 0; 
    }

    //SELECT * FROM table_name
    if (input[1] == "*" && input.size() == 4) 
    {
        for (auto &row : tableData) 
        {
            for (auto &col : row) 
            {
                cout << col << "\t\t";
            }
            cout << endl;
        }
    }
     
    //SELECT * FROM table_name WHERE condition
    else if (input[1] == "*" && input.size() >= 7 && input[4] == "where") 
    {
        string column = input[5];  // Column name "year"
        string condition = input[6];  // Comparison operator ">", "<", "="
        string value = input[7];  // Value to compare with "2000"

        int colIdx = giveCorrAttribute(column);
        if (colIdx == -1) return 0;

        for (auto &row : tableData) 
        {
            if (colIdx < row.size()) 
            {
                if (evaluateCondition(row[colIdx], condition, value)) 
                {
                    for (auto & it : row) 
                    {
                        cout << it << "\t\t";
                    }
                    cout << endl;
                }
            }
        }
    } 
    //SELECT <attributes> FROM table_name
    else if (input[1] != "*" && input.size() >= 4) 
    {
        
        vector<int> selectedColumns;
        for (int i = 1; i < input.size() - 2; i++) 
        {
            int colIdx = giveCorrAttribute(input[i]);
            if (colIdx != -1) 
            {
                selectedColumns.push_back(colIdx);
            }
        }

        // Display the header row
        for (int i = 0; i < selectedColumns.size(); i++) {
            cout << input[i + 1] << "\t\t";
        }
        cout << endl;

        // Display the corresponding data rows
        for (auto &row : tableData) 
        {
            for (int idx : selectedColumns) 
            {
                cout << row[idx] << "\t\t";
            }
            cout << endl;
        }
    }
    else {
        return 0;  
    }

    return 1;
}

int main() {
    while (true) 
    {
        string s;
        cout << "Please give the query which you want to perform: " << endl;
        cout << "1. SELECT * FROM table_name" << endl;
        cout << "2. SELECT * FROM table_name WHERE <condition>" << endl;
        cout << "3. SELECT <attributes> FROM table_name" << endl;
        cout << "For example: SELECT year, director FROM movie WHERE year > 2000" << endl;
        cin.ignore();
        getline(cin, s);

        int check = checkInstruction(s);
        if (check == 0) {
            cout << "Invalid query" << endl;
        }
    }
}

