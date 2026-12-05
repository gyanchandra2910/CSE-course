#include <GL/glut.h>
#include <iostream>
#include <cmath>
using namespace std;

// Changed to integers
int ox, oy, oz, length1, width1, height1;
int original[8][3], rotated[8][3];
int viewSize;

int edges[12][2] = {
    {0, 1}, {1, 2}, {2, 3}, {3, 0},
    {4, 5}, {5, 6}, {6, 7}, {7, 4},
    {0, 4}, {1, 5}, {2, 6}, {3, 7}
};

void multiplyMatrix(float A[4][4], float B[4][4], float C[4][4])
{
    for (int i = 0; i < 4; i++)
        for (int j = 0; j < 4; j++)
        {
            C[i][j] = 0;
            for (int k = 0; k < 4; k++)
                C[i][j] += A[i][k] * B[k][j];
        }
}

void generateVertices()
{
    // Vertices are now purely integers
    int vertex[8][3] = {
        {ox,           oy,          oz},
        {ox + length1, oy,          oz},
        {ox + length1, oy + width1, oz},
        {ox,           oy + width1, oz},
        {ox,           oy,          oz + height1},
        {ox + length1, oy,          oz + height1},
        {ox + length1, oy + width1, oz + height1},
        {ox,           oy + width1, oz + height1}
    };

    for (int i = 0; i < 8; i++)
        for (int j = 0; j < 3; j++)
            original[i][j] = vertex[i][j];
}

void rotateCuboid()
{
    float angle = -45.0f * 3.14159265f / 180.0f;

    // Matrix math still needs floats to prevent cos/sin from turning into 0
    float T1[4][4] = {
        {1,  0,  0, 0},
        {0,  1,  0, 0},
        {0,  0,  1, 0},
        {(float)-ox, (float)-oy, (float)-oz, 1}
    };

    float R[4][4] = {
        { cos(angle), 0, -sin(angle), 0},
        { 0,          1,  0,          0},
        { sin(angle), 0,  cos(angle), 0},
        { 0,          0,  0,          1}
    };

    float T2[4][4] = {
        {1,  0,  0, 0},
        {0,  1,  0, 0},
        {0,  0,  1, 0},
        {(float)ox, (float)oy, (float)oz, 1}
    };

    float temp[4][4], M[4][4];
    multiplyMatrix(T1, R, temp);
    multiplyMatrix(temp, T2, M);

    for (int i = 0; i < 8; i++)
    {
        float p[4] = {(float)original[i][0], (float)original[i][1], (float)original[i][2], 1};
        float result[4] = {0, 0, 0, 0};

        for (int j = 0; j < 4; j++)
            for (int k = 0; k < 4; k++)
                result[j] += p[k] * M[k][j];

        // Round back to integer for final storage and pixel rendering
        rotated[i][0] = round(result[0]);
        rotated[i][1] = round(result[1]);
        rotated[i][2] = round(result[2]);
    }
}

void printVertices()
{
    // Removed iomanip/setprecision since we are printing whole numbers now
    cout << "\n45 degree clockwise rotation about reference Y-axis\n";
    cout << "Vertex      Original (x, y, z)          Rotated (x', y', z')\n";
    cout << "----------------------------------------------------------------\n";

    for (int i = 0; i < 8; i++)
    {
        cout << "V" << i << "       ("
             << original[i][0] << ", " << original[i][1] << ", " << original[i][2]
             << ")       ("
             << rotated[i][0] << ", " << rotated[i][1] << ", " << rotated[i][2]
             << ")\n";
    }
}

void drawText(int x, int y, int z, const char* text)
{
    glRasterPos3i(x, y, z);
    while (*text)
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, *text++);
}

void drawAxes()
{
    glLineWidth(3);
    glBegin(GL_LINES);

    glColor3f(1, 0, 0);
    glVertex3i(ox, oy, oz);
    glVertex3i(ox + 2 * viewSize, oy, oz);

    glColor3f(0, 1, 0);
    glVertex3i(ox, oy, oz);
    glVertex3i(ox, oy + 2 * viewSize, oz);

    glColor3f(0, 0, 1);
    glVertex3i(ox, oy, oz);
    glVertex3i(ox, oy, oz + 2 * viewSize);
    glEnd();

    glColor3f(1, 0, 0);
    drawText(ox + 2 * viewSize, oy, oz, "X");
    glColor3f(0, 1, 0);
    drawText(ox, oy + 2 * viewSize, oz, "Y");
    glColor3f(0, 0, 1);
    drawText(ox, oy, oz + 2 * viewSize, "Z");
}

void drawCuboid(int vertex[8][3])
{
    glBegin(GL_LINES);
    for (int i = 0; i < 12; i++)
    {
        // Changed to glVertex3iv (Integer Vector)
        glVertex3iv(vertex[edges[i][0]]);
        glVertex3iv(vertex[edges[i][1]]);
    }
    glEnd();

    glPointSize(6);
    glBegin(GL_POINTS);
    for (int i = 0; i < 8; i++)
        glVertex3iv(vertex[i]); // Integer Vector
    glEnd();
}

void display()
{
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();

    // gluLookAt still requires double/float internally for its calculations
    gluLookAt(ox + 4.0 * viewSize, oy + 3.0 * viewSize, oz + 4.0 * viewSize,
              ox, oy, oz, 0, 1, 0);

    drawAxes();

    glLineWidth(2);
    glColor3f(1, 1, 1);
    drawCuboid(original);

    glLineWidth(3);
    glColor3f(1, 1, 0);
    drawCuboid(rotated);

    glFlush();
}

void reshape(int width, int height)
{
    if (height <= 0) height = 1;

    glViewport(0, 0, width, height);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluPerspective(60, (float)width / height,
                   0.01f * viewSize, 100.0f * viewSize);
    glMatrixMode(GL_MODELVIEW);
}

void init()
{
    glClearColor(0, 0, 0, 1);
    glEnable(GL_DEPTH_TEST);
}

int main(int argc, char** argv)
{
    cout << "Enter reference origin (x y z): ";
    cin >> ox >> oy >> oz;

    cout << "Enter length, width and height: ";
    cin >> length1 >> width1 >> height1;

    if (length1 <= 0 || width1 <= 0 || height1 <= 0)
    {
        cout << "All dimensions must be positive.\n";
        return 0;
    }

    viewSize = length1;
    if (width1 > viewSize) viewSize = width1;
    if (height1 > viewSize) viewSize = height1;

    generateVertices();
    rotateCuboid();
    printVertices();

    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB | GLUT_DEPTH);
    glutInitWindowSize(900, 700);
    glutInitWindowPosition(100, 100);
    glutCreateWindow("3D Cuboid: Integer Based Coordinates");

    init();
    glutDisplayFunc(display);
    glutReshapeFunc(reshape);
    glutMainLoop();

    return 0;
}