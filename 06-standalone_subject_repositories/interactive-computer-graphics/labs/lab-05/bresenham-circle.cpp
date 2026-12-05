#include<bits/stdc++.h>
#include<GL/glut.h>
using namespace std;

int r = 0;
int xc = 0, yc = 0;
int viewSize = 400;

void plot_points(int x, int y)
{
    glVertex2i(xc + x, yc + y);
    glVertex2i(xc - x, yc + y);
    glVertex2i(xc + x, yc - y);
    glVertex2i(xc - x, yc - y);

    glVertex2i(xc + y, yc + x);
    glVertex2i(xc - y, yc + x);
    glVertex2i(xc + y, yc - x);
    glVertex2i(xc - y, yc - x);
}

void circle_algo()
{
    int x = 0;
    int y = r;
    int d = 3 - 2 * r;

    while(x <= y)
    {
        plot_points(x, y);

        if(d < 0)
        {
            d = d + 4 * x + 6;
        }
        else
        {
            d = d + 4 * (x - y) + 10;
            y = y - 1;
        }

        x = x + 1;
    }
}

void display()
{
    glClear(GL_COLOR_BUFFER_BIT);

    // X-axis and Y-axis
    glColor3f(0.0f, 0.0f, 0.0f);
    glPointSize(1.0f);

    glBegin(GL_POINTS);

    for(int i = -viewSize; i <= viewSize; i++)
    {
        glVertex2i(i, 0);
        glVertex2i(0, i);
    }

    glEnd();


    // Circle
    glColor3f(1.0f, 0.0f, 0.0f);
    glPointSize(3.0f);

    glBegin(GL_POINTS);

    circle_algo();

    glEnd();

    glFlush();
}

void init()
{
    viewSize = max(
        400,
        max(abs(xc), abs(yc)) + r + 20
    );

    glClearColor(
        1.0f,
        1.0f,
        1.0f,
        1.0f
    );

    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();

    gluOrtho2D(
        -viewSize,
        viewSize,
        -viewSize,
        viewSize
    );

    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
}

int main(int argc, char **argv)
{
    cout << "Enter the centre coordinate of the circle(x, y)" << endl;
    cin >> xc >> yc;

    cout << "Enter the radius of the circle" << endl;
    cin >> r;

    glutInit(&argc, argv);

    glutInitDisplayMode(
        GLUT_SINGLE | GLUT_RGB
    );

    glutInitWindowSize(
        1000,
        1000
    );

    glutCreateWindow(
        "Hello gyan"
    );

    init();

    glutDisplayFunc(display);

    glutMainLoop();

    return 0;
}