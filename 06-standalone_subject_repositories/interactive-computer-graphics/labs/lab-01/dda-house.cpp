#include <GL/freeglut.h>
#include <cmath>

// ---------------- House coordinates ----------------
// Wall (rectangle)
float wallX0 = 100, wallY0 = 50, wallX1 = 400, wallY1 = 300;

// Roof (triangle)
float roofApexX = 250, roofApexY = 550;
float roofLX = 100, roofLY = 300;
float roofRX = 400, roofRY = 300;

// Door (rectangle)
float doorX0 = 220, doorY0 = 50, doorX1 = 280, doorY1 = 180;

// Windows (rectangles)
float win1X0 = 140, win1Y0 = 190, win1X1 = 190, win1Y1 = 240;
float win2X0 = 310, win2Y0 = 190, win2X1 = 360, win2Y1 = 240;

// ---------------- Colors ----------------
// index: 0 = roof, 1 = wall, 2 = door, 3 = window1, 4 = window2
float colors[5][3] = {
    {0.90f, 0.30f, 0.35f},   // roof - red
    {0.30f, 0.75f, 0.95f},   // wall - blue
    {1.00f, 1.00f, 1.00f},   // door - white
    {1.00f, 1.00f, 1.00f},   // window1 - white
    {1.00f, 1.00f, 1.00f}    // window2 - white
};

// a small palette to cycle through when 'c' is pressed
float palette[6][3] = {
    {0.90f, 0.30f, 0.35f},
    {0.30f, 0.75f, 0.95f},
    {1.00f, 0.85f, 0.20f},
    {0.40f, 0.80f, 0.40f},
    {0.60f, 0.40f, 0.80f},
    {1.00f, 1.00f, 1.00f}
};
int paletteIndex[5] = {0, 1, 5, 5, 5};

int selected = 0; // currently selected part (0=roof,1=wall,2=door,3=win1,4=win2)

// ---------------- DDA Line Algorithm ----------------
void putPixel(int x, int y)
{
    glBegin(GL_POINTS);
    glVertex2i(x, y);
    glEnd();
}

void ddaLine(int x0, int y0, int x1, int y1)
{
    int dx = x1 - x0;
    int dy = y1 - y0;
    int steps;

    if (abs(dx) > abs(dy))
        steps = abs(dx);
    else
        steps = abs(dy);

    if (steps == 0)
    {
        putPixel(x0, y0);
        return;
    }

    float xInc = dx / (float)steps;
    float yInc = dy / (float)steps;

    float x = x0, y = y0;
    for (int i = 0; i <= steps; i++)
    {
        putPixel((int)(x + 0.5f), (int)(y + 0.5f));
        x += xInc;
        y += yInc;
    }
}

void drawRectOutline(float x0, float y0, float x1, float y1)
{
    ddaLine(x0, y0, x1, y0);
    ddaLine(x1, y0, x1, y1);
    ddaLine(x1, y1, x0, y1);
    ddaLine(x0, y1, x0, y0);
}

// ---------------- Drawing the house ----------------
void drawHouse()
{
    // ----- Wall (fill + outline) -----
    glColor3fv(colors[1]);
    glBegin(GL_POLYGON);
        glVertex2f(wallX0, wallY0);
        glVertex2f(wallX1, wallY0);
        glVertex2f(wallX1, wallY1);
        glVertex2f(wallX0, wallY1);
    glEnd();

    glColor3f(0, 0, 0);
    drawRectOutline(wallX0, wallY0, wallX1, wallY1);

    // ----- Roof (fill + outline) -----
    glColor3fv(colors[0]);
    glBegin(GL_POLYGON);
        glVertex2f(roofLX, roofLY);
        glVertex2f(roofApexX, roofApexY);
        glVertex2f(roofRX, roofRY);
    glEnd();

    glColor3f(0, 0, 0);
    ddaLine(roofLX, roofLY, roofApexX, roofApexY);
    ddaLine(roofApexX, roofApexY, roofRX, roofRY);
    ddaLine(roofRX, roofRY, roofLX, roofLY);

    // ----- Door (fill + outline) -----
    glColor3fv(colors[2]);
    glBegin(GL_POLYGON);
        glVertex2f(doorX0, doorY0);
        glVertex2f(doorX1, doorY0);
        glVertex2f(doorX1, doorY1);
        glVertex2f(doorX0, doorY1);
    glEnd();

    glColor3f(0, 0, 0);
    drawRectOutline(doorX0, doorY0, doorX1, doorY1);

    // ----- Window 1 (fill + outline) -----
    glColor3fv(colors[3]);
    glBegin(GL_POLYGON);
        glVertex2f(win1X0, win1Y0);
        glVertex2f(win1X1, win1Y0);
        glVertex2f(win1X1, win1Y1);
        glVertex2f(win1X0, win1Y1);
    glEnd();

    glColor3f(0, 0, 0);
    drawRectOutline(win1X0, win1Y0, win1X1, win1Y1);

    // ----- Window 2 (fill + outline) -----
    glColor3fv(colors[4]);
    glBegin(GL_POLYGON);
        glVertex2f(win2X0, win2Y0);
        glVertex2f(win2X1, win2Y0);
        glVertex2f(win2X1, win2Y1);
        glVertex2f(win2X0, win2Y1);
    glEnd();

    glColor3f(0, 0, 0);
    drawRectOutline(win2X0, win2Y0, win2X1, win2Y1);
}

// ---------------- Point in rectangle test ----------------
bool inRect(float px, float py, float x0, float y0, float x1, float y1)
{
    return (px >= x0 && px <= x1 && py >= y0 && py <= y1);
}

// ---------------- Point in roof triangle test ----------------
bool inRoof(float px, float py)
{
    float d1 = (px - roofLX) * (roofApexY - roofLY) - (roofApexX - roofLX) * (py - roofLY);
    float d2 = (px - roofApexX) * (roofRY - roofApexY) - (roofRX - roofApexX) * (py - roofApexY);
    float d3 = (px - roofRX) * (roofLY - roofRY) - (roofLX - roofRX) * (py - roofRY);

    bool hasNeg = (d1 < 0) || (d2 < 0) || (d3 < 0);
    bool hasPos = (d1 > 0) || (d2 > 0) || (d3 > 0);
    return !(hasNeg && hasPos);
}

// ---------------- Display ----------------
void display()
{
    glClear(GL_COLOR_BUFFER_BIT);
    drawHouse();
    glutSwapBuffers();
}

void reshape(int w, int h)
{
    glViewport(0, 0, w, h);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0, 500, 0, 600);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
}

// ---------------- Keyboard ----------------
void keyboard(unsigned char key, int x, int y)
{
    if (key == '1') selected = 0;
    else if (key == '2') selected = 1;
    else if (key == '3') selected = 2;
    else if (key == '4') selected = 3;
    else if (key == '5') selected = 4;
    else if (key == 'c' || key == 'C')
    {
        paletteIndex[selected] = (paletteIndex[selected] + 1) % 6;
        colors[selected][0] = palette[paletteIndex[selected]][0];
        colors[selected][1] = palette[paletteIndex[selected]][1];
        colors[selected][2] = palette[paletteIndex[selected]][2];
    }
    else if (key == 27) // ESC
        exit(0);

    glutPostRedisplay();
}

// ---------------- Mouse ----------------
void mouse(int button, int state, int x, int y)
{
    if (button != GLUT_LEFT_BUTTON || state != GLUT_DOWN)
        return;

    // convert window coords to world coords
    float wx = x * (500.0f / glutGet(GLUT_WINDOW_WIDTH));
    float wy = 600.0f - y * (600.0f / glutGet(GLUT_WINDOW_HEIGHT));

    if (inRect(wx, wy, win1X0, win1Y0, win1X1, win1Y1))
        selected = 3;
    else if (inRect(wx, wy, win2X0, win2Y0, win2X1, win2Y1))
        selected = 4;
    else if (inRect(wx, wy, doorX0, doorY0, doorX1, doorY1))
        selected = 2;
    else if (inRoof(wx, wy))
        selected = 0;
    else if (inRect(wx, wy, wallX0, wallY0, wallX1, wallY1))
        selected = 1;
    else
        return;

    paletteIndex[selected] = (paletteIndex[selected] + 1) % 6;
    colors[selected][0] = palette[paletteIndex[selected]][0];
    colors[selected][1] = palette[paletteIndex[selected]][1];
    colors[selected][2] = palette[paletteIndex[selected]][2];

    glutPostRedisplay();
}

// ---------------- Main ----------------
int main(int argc, char** argv)
{
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB);
    glutInitWindowSize(500, 600);
    glutInitWindowPosition(100, 50);
    glutCreateWindow("House using DDA Algorithm");

    glClearColor(1, 1, 1, 1);
    gluOrtho2D(0, 500, 0, 600);

    glutDisplayFunc(display);
    glutReshapeFunc(reshape);
    glutKeyboardFunc(keyboard);
    glutMouseFunc(mouse);

    glutMainLoop();
    return 0;
}