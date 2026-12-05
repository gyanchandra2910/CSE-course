#include <GL/glut.h>
#include <iostream>
#include <iomanip>
#include <bitset>
#include <cmath>
#include <string>

using namespace std;

const double X_MIN = 100.0;
const double Y_MIN = 100.0;
const double X_MAX = 400.0;
const double Y_MAX = 300.0;

// Outcode order while printing: TOP BOTTOM RIGHT LEFT
const int LEFT   = 1;  // 0001
const int RIGHT  = 2;  // 0010
const int BOTTOM = 4;  // 0100
const int TOP    = 8;  // 1000

double ox1, oy1, ox2, oy2; // original line
double cx1, cy1, cx2, cy2; // clipped line
bool accepted = false;

int computeCode(double x, double y)
{
    int code = 0;

    if (x < X_MIN)
        code |= LEFT;
    else if (x > X_MAX)
        code |= RIGHT;

    if (y < Y_MIN)
        code |= BOTTOM;
    else if (y > Y_MAX)
        code |= TOP;

    return code;
}

string boundaryName(int code)
{
    if (code & TOP) return "TOP";
    if (code & BOTTOM) return "BOTTOM";
    if (code & RIGHT) return "RIGHT";
    return "LEFT";
}

bool cohenSutherlandClip(double &x1, double &y1,
                         double &x2, double &y2)
{
    int code1 = computeCode(x1, y1);
    int code2 = computeCode(x2, y2);

    cout << "Initial region code of P1 = " << bitset<4>(code1) << '\n';
    cout << "Initial region code of P2 = " << bitset<4>(code2) << '\n';

    while (true)
    {
        // Both endpoints are inside: 0000 OR 0000 = 0000.
        if ((code1 | code2) == 0)
        {
            cout << "\nTrivial acceptance: both endpoints are inside.\n";
            return true;
        }

        // Both endpoints share an outside region: AND is non-zero.
        if ((code1 & code2) != 0)
        {
            cout << "\nTrivial rejection: code1 AND code2 = "
                 << bitset<4>(code1 & code2) << " (non-zero).\n";
            return false;
        }

        // Select one endpoint which is outside the window.
        int codeOut = (code1 != 0) ? code1 : code2;
        double x = 0.0, y = 0.0;

        // Intersections use the parametric/slope form of the same line.
        if (codeOut & TOP)
        {
            y = Y_MAX;
            x = x1 + (x2 - x1) * (Y_MAX - y1) / (y2 - y1);
        }
        else if (codeOut & BOTTOM)
        {
            y = Y_MIN;
            x = x1 + (x2 - x1) * (Y_MIN - y1) / (y2 - y1);
        }
        else if (codeOut & RIGHT)
        {
            x = X_MAX;
            y = y1 + (y2 - y1) * (X_MAX - x1) / (x2 - x1);
        }
        else
        {
            x = X_MIN;
            y = y1 + (y2 - y1) * (X_MIN - x1) / (x2 - x1);
        }

        cout << "Intersection with " << boundaryName(codeOut)
             << " boundary = (" << x << ", " << y << ")\n";

        // Replace the selected outside endpoint and recompute its code.
        if (codeOut == code1)
        {
            x1 = x;
            y1 = y;
            code1 = computeCode(x1, y1);
            cout << "New region code of P1 = " << bitset<4>(code1) << '\n';
        }
        else
        {
            x2 = x;
            y2 = y;
            code2 = computeCode(x2, y2);
            cout << "New region code of P2 = " << bitset<4>(code2) << '\n';
        }
    }
}

void drawText(float x, float y, const char *text)
{
    glRasterPos2f(x, y);
    while (*text)
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, *text++);
}

void display()
{
    glClear(GL_COLOR_BUFFER_BIT);

    // Rectangular clipping window.
    glColor3f(1.0f, 1.0f, 1.0f);
    glLineWidth(2.0f);
    glBegin(GL_LINE_LOOP);
        glVertex2d(X_MIN, Y_MIN);
        glVertex2d(X_MAX, Y_MIN);
        glVertex2d(X_MAX, Y_MAX);
        glVertex2d(X_MIN, Y_MAX);
    glEnd();

    // Complete original line in dashed grey.
    glEnable(GL_LINE_STIPPLE);
    glLineStipple(1, 0x00FF);
    glColor3f(0.55f, 0.55f, 0.55f);
    glLineWidth(2.0f);
    glBegin(GL_LINES);
        glVertex2d(ox1, oy1);
        glVertex2d(ox2, oy2);
    glEnd();
    glDisable(GL_LINE_STIPPLE);

    // Accepted portion after Cohen-Sutherland clipping.
    if (accepted)
    {
        glColor3f(0.0f, 1.0f, 0.0f);
        glLineWidth(5.0f);
        glBegin(GL_LINES);
            glVertex2d(cx1, cy1);
            glVertex2d(cx2, cy2);
        glEnd();

        glColor3f(0.0f, 1.0f, 0.0f);
        drawText(10.0f, 475.0f,
                 "Grey dashed: original line   Green: clipped line");
    }
    else
    {
        glColor3f(1.0f, 0.3f, 0.3f);
        drawText(10.0f, 475.0f,
                 "Grey dashed: original line   Result: line rejected");
    }

    glFlush();
}

void init()
{
    glClearColor(0.08f, 0.08f, 0.08f, 1.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0.0, 500.0, 0.0, 500.0);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
}

int main(int argc, char **argv)
{
    cout << fixed << setprecision(2);
    cout << "Clipping window: X = [" << X_MIN << ", " << X_MAX
         << "], Y = [" << Y_MIN << ", " << Y_MAX << "]\n";
    cout << "Outcode bit order: TOP BOTTOM RIGHT LEFT\n";
    cout << "Enter P1 (x1 y1): ";
    cin >> ox1 >> oy1;
    cout << "Enter P2 (x2 y2): ";
    cin >> ox2 >> oy2;

    cx1 = ox1;
    cy1 = oy1;
    cx2 = ox2;
    cy2 = oy2;

    cout << "\nOriginal line: (" << ox1 << ", " << oy1 << ") to ("
         << ox2 << ", " << oy2 << ")\n";

    accepted = cohenSutherlandClip(cx1, cy1, cx2, cy2);

    if (accepted)
    {
        cout << "Final clipped line: (" << cx1 << ", " << cy1
             << ") to (" << cx2 << ", " << cy2 << ")\n";
    }
    else
    {
        cout << "Final result: line lies completely outside the window.\n";
    }

    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(700, 700);
    glutInitWindowPosition(100, 100);
    glutCreateWindow("Cohen-Sutherland Line Clipping");
    init();
    glutDisplayFunc(display);
    glutMainLoop();
    return 0;
}
