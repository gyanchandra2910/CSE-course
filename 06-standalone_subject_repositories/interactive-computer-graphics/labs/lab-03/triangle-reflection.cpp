#include <bits/stdc++.h>
#include <GL/glut.h>

using namespace std;

// Parameters of the line y = mx + c.
float m, c;

// Angle made by the line with the positive x-axis.
float theta;

// Triangle PQR from the notes in homogeneous row-vector form [x y 1].
float triangle[3][3] = {
    {2.0f, 4.0f, 1.0f},
    {4.0f, 6.0f, 1.0f},
    {2.0f, 6.0f, 1.0f}
};

float reflectedTriangle[3][3];
float reflectionMatrix[3][3];
float viewLimit = 10.0f;

// Multiply two 3 x 3 matrices.
void multiplyMatrices(
    float A[3][3],
    float B[3][3],
    float result[3][3]
)
{
    float temp[3][3] = {0.0f};

    for (int i = 0; i < 3; i++)
    {
        for (int j = 0; j < 3; j++)
        {
            for (int k = 0; k < 3; k++)
            {
                temp[i][j] += A[i][k] * B[k][j];
            }
        }
    }

    for (int i = 0; i < 3; i++)
    {
        for (int j = 0; j < 3; j++)
        {
            result[i][j] = temp[i][j];
        }
    }
}

// Form the composite matrix taught in the notes:
// RT = T * R * M * R_inverse * T_inverse.
void buildReflectionMatrix()
{
    theta = atan(m);

    float cosTheta = cos(theta);
    float sinTheta = sin(theta);

    // Step 1: Translate the line by (0, -c)
    // so that it passes through the origin.
    float T[3][3] = {
        {1.0f, 0.0f, 0.0f},
        {0.0f, 1.0f, 0.0f},
        {0.0f,   -c, 1.0f}
    };

    // Step 2: Rotate clockwise by theta
    // to align the line with the x-axis.
    float R[3][3] = {
        { cosTheta, -sinTheta, 0.0f},
        { sinTheta,  cosTheta, 0.0f},
        {      0.0f,       0.0f, 1.0f}
    };

    // Step 3: Reflect about the x-axis.
    float M[3][3] = {
        {1.0f,  0.0f, 0.0f},
        {0.0f, -1.0f, 0.0f},
        {0.0f,  0.0f, 1.0f}
    };

    // Step 4: Apply the inverse rotation.
    float RInverse[3][3] = {
        { cosTheta, sinTheta, 0.0f},
        {-sinTheta, cosTheta, 0.0f},
        {      0.0f,      0.0f, 1.0f}
    };

    // Step 5: Apply the reverse translation (0, c).
    float TInverse[3][3] = {
        {1.0f, 0.0f, 0.0f},
        {0.0f, 1.0f, 0.0f},
        {0.0f,    c, 1.0f}
    };

    float temp1[3][3];
    float temp2[3][3];
    float temp3[3][3];

    // RT = T * R * M * R_inverse * T_inverse
    multiplyMatrices(T, R, temp1);
    multiplyMatrices(temp1, M, temp2);
    multiplyMatrices(temp2, RInverse, temp3);
    multiplyMatrices(
        temp3,
        TInverse,
        reflectionMatrix
    );
}

// Apply the composite matrix to all three vertices.
void calculateReflectedTriangle()
{
    // Reflected Triangle = Original Triangle * RT
    multiplyMatrices(
        triangle,
        reflectionMatrix,
        reflectedTriangle
    );
}

// Select a coordinate range large enough to show both triangles.
void calculateViewLimit()
{
    float largestCoordinate = max(1.0f, fabs(c));

    for (int i = 0; i < 3; i++)
    {
        largestCoordinate = max(
            largestCoordinate,
            fabs(triangle[i][0])
        );

        largestCoordinate = max(
            largestCoordinate,
            fabs(triangle[i][1])
        );

        largestCoordinate = max(
            largestCoordinate,
            fabs(reflectedTriangle[i][0])
        );

        largestCoordinate = max(
            largestCoordinate,
            fabs(reflectedTriangle[i][1])
        );
    }

    viewLimit = max(
        10.0f,
        largestCoordinate + 2.0f
    );
}

// Draw the coordinate axes.
void drawAxes()
{
    glColor3f(0.6f, 0.6f, 0.6f);
    glLineWidth(1.0f);

    glBegin(GL_LINES);

    // X-axis
    glVertex2f(-viewLimit, 0.0f);
    glVertex2f(viewLimit, 0.0f);

    // Y-axis
    glVertex2f(0.0f, -viewLimit);
    glVertex2f(0.0f, viewLimit);

    glEnd();
}

// Draw the reflection line y = mx + c in red.
void drawReflectionLine()
{
    float x1 = -viewLimit;
    float y1 = m * x1 + c;

    float x2 = viewLimit;
    float y2 = m * x2 + c;

    glColor3f(1.0f, 0.0f, 0.0f);
    glLineWidth(2.0f);

    glBegin(GL_LINES);

    glVertex2f(x1, y1);
    glVertex2f(x2, y2);

    glEnd();
}

// Draw a triangle using the specified colour.
void drawTriangle(
    float vertices[3][3],
    float red,
    float green,
    float blue
)
{
    glColor3f(red, green, blue);
    glLineWidth(3.0f);

    // Draw the three sides of the triangle.
    glBegin(GL_LINE_LOOP);

    for (int i = 0; i < 3; i++)
    {
        glVertex2f(
            vertices[i][0],
            vertices[i][1]
        );
    }

    glEnd();

    // Highlight the three vertices.
    glPointSize(7.0f);

    glBegin(GL_POINTS);

    for (int i = 0; i < 3; i++)
    {
        glVertex2f(
            vertices[i][0],
            vertices[i][1]
        );
    }

    glEnd();
}

// Display the original triangle, reflected triangle,
// axes, and reflection line.
void display()
{
    glClear(GL_COLOR_BUFFER_BIT);

    drawAxes();
    drawReflectionLine();

    // Original triangle in blue.
    drawTriangle(
        triangle,
        0.0f,
        0.0f,
        1.0f
    );

    // Reflected triangle in green.
    drawTriangle(
        reflectedTriangle,
        0.0f,
        0.7f,
        0.0f
    );

    glFlush();
}

// Initialize the OpenGL projection and background.
void init()
{
    // Set the background colour to white.
    glClearColor(
        1.0f,
        1.0f,
        1.0f,
        1.0f
    );

    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();

    gluOrtho2D(
        -viewLimit,
        viewLimit,
        -viewLimit,
        viewLimit
    );
}

// Print the composite matrix and reflected coordinates.
void printResults()
{
    float angleInDegrees =
        theta * 180.0f / acos(-1.0f);

    cout << fixed << setprecision(3);

    cout << "\nTheta = tan^(-1)(m) = "
         << angleInDegrees
         << " degrees\n";

    cout << "\nComposite matrix "
         << "RT = T * R * M * R_inverse * T_inverse:\n";

    for (int i = 0; i < 3; i++)
    {
        for (int j = 0; j < 3; j++)
        {
            cout << setw(10)
                 << reflectionMatrix[i][j];
        }

        cout << "\n";
    }

    cout << "\nOriginal and reflected vertices:\n";

    for (int i = 0; i < 3; i++)
    {
        cout << "("
             << triangle[i][0] << ", "
             << triangle[i][1] << ") -> ("
             << reflectedTriangle[i][0] << ", "
             << reflectedTriangle[i][1] << ")\n";
    }

    cout << "\nBlue: Original triangle"
         << "\nGreen: Reflected triangle"
         << "\nRed: Line y = mx + c\n";
}

int main(int argc, char** argv)
{
    // The question specifically asks the user
    // to enter the values of m and c.
    cout << "Enter the slope m: ";
    cin >> m;

    cout << "Enter the y-intercept c: ";
    cin >> c;

    if (!cin)
    {
        cout << "Invalid input. "
             << "Please enter numeric values for m and c.\n";

        return 1;
    }

    // Construct the composite matrix
    // and calculate the reflected triangle.
    buildReflectionMatrix();
    calculateReflectedTriangle();
    calculateViewLimit();
    printResults();

    // Initialize GLUT.
    glutInit(&argc, argv);

    glutInitDisplayMode(
        GLUT_SINGLE | GLUT_RGB
    );

    glutInitWindowSize(800, 800);
    glutInitWindowPosition(100, 100);

    glutCreateWindow(
        "Triangle Reflection about y = mx + c"
    );

    init();

    // Register the display callback.
    glutDisplayFunc(display);

    // Start the GLUT event-processing loop.
    glutMainLoop();

    return 0;
}