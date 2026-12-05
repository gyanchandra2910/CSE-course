#include <GL/freeglut.h>
#include <algorithm>
#include <cstdlib>
#include <iostream>

// User se liye gaye ellipse ke inputs
int xc = 0;
int yc = 0;
int rx = 0;
int ry = 0;

// Ye logical drawing area ellipse ke around automatically set hoga
// Isse center ya radii change karne par bhi ellipse window ke andar dikhega

double worldLeft = 0.0;
double worldRight = 0.0;
double worldBottom = 0.0;
double worldTop = 0.0;

// First quadrant ka ek point milne par ellipse ki four-way symmetry se
// baaki teen symmetric points bhi plot kar dete hain
void plotFourSymmetricPoints(int x, int y)
{
    glVertex2i(xc + x, yc + y);
    glVertex2i(xc - x, yc + y);
    glVertex2i(xc + x, yc - y);
    glVertex2i(xc - x, yc - y);
}

// Midpoint Ellipse Drawing Algorithm ka main function
void drawMidpointEllipse()
{
    // Ellipse ke top point (0, ry) se start karte hain
    long long x = 0;
    long long y = ry;

    // Baar-baar square calculate na karna pade, isliye pehle store kar rahe hain
    const long double rx2 = static_cast<long double>(rx) * rx;
    const long double ry2 = static_cast<long double>(ry) * ry;
    const long double twoRx2 = 2.0L * rx2;
    const long double twoRy2 = 2.0L * ry2;

    // dx aur dy ellipse ke slope/region condition ko efficiently track karte hain
    // dx = 2 * ry^2 * x
    // dy = 2 * rx^2 * y
    long double dx = 0.0L;
    long double dy = twoRx2 * y;

    // Region 1 ka initial decision parameter:
    // p1 = F(1, ry - 1/2)
    long double p1 = ry2 - (rx2 * ry) + (0.25L * rx2);

    // Algorithm individual pixels generate karta hai, isliye GL_POINTS use hua hai
    glBegin(GL_POINTS);

    // REGION 1:
    // Jab dx < dy hota hai tab |slope| < 1 hota hai
    // Yahan x har step par increase hota hai aur y same ya y-1 choose hota hai
    while (dx < dy)
    {
        plotFourSymmetricPoints(static_cast<int>(x), static_cast<int>(y));

        if (p1 < 0.0L)
        {
            // Midpoint ellipse ke andar hai, isliye East pixel (x+1, y) choose hoga
            ++x;
            dx += twoRy2;
            p1 += dx + ry2;
        }
        else
        {
            // Midpoint boundary ke bahar/on hai, isliye South-East (x+1, y-1)
            ++x;
            --y;
            dx += twoRy2;
            dy -= twoRx2;
            p1 += dx - dy + ry2;
        }
    }

    // Region 1 se Region 2 me aane ke baad naya midpoint use hota hai:
    // M2 = (x + 1/2, y - 1)
    long double p2 =
        ry2 * (x + 0.5L) * (x + 0.5L) +
        rx2 * (y - 1.0L) * (y - 1.0L) -
        rx2 * ry2;

    // REGION 2:
    // Yahan |slope| >= 1 hota hai
    // y har step par decrease hota hai aur x same ya x+1 choose hota hai
    while (y >= 0)
    {
        plotFourSymmetricPoints(static_cast<int>(x), static_cast<int>(y));

        if (p2 > 0.0L)
        {
            // Midpoint ellipse ke bahar hai, isliye South pixel (x, y-1)
            --y;
            dy -= twoRx2;
            p2 += rx2 - dy;
        }
        else
        {
            // Midpoint ellipse ke andar/on hai, isliye South-East (x+1, y-1)
            ++x;
            --y;
            dx += twoRy2;
            dy -= twoRx2;
            p2 += dx - dy + rx2;
        }
    }

    glEnd();
}

// Window ko redraw karne ke liye GLUT is callback ko call karta hai
void display()
{
    glClear(GL_COLOR_BUFFER_BIT);

    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();

    // Ellipse ka colour black rakha hai
    glColor3f(0.0f, 0.0f, 0.0f);
    drawMidpointEllipse();

    // Double buffering use hui hai, isliye completed frame show kar rahe hain
    glutSwapBuffers();
}

// Window resize hone par projection aur viewport yahan set hota hai
void reshape(int width, int height)
{
    if (width <= 0)
        width = 1;
    if (height <= 0)
        height = 1;

    const double worldWidth = worldRight - worldLeft;
    const double worldHeight = worldTop - worldBottom;
    const double worldAspect = worldWidth / worldHeight;
    const double windowAspect = static_cast<double>(width) / height;

    int viewportX = 0;
    int viewportY = 0;
    int viewportWidth = width;
    int viewportHeight = height;

    // Aspect ratio preserve kar rahe hain taaki resize par ellipse distort na ho
    if (windowAspect > worldAspect)
    {
        viewportWidth = static_cast<int>(height * worldAspect);
        viewportX = (width - viewportWidth) / 2;
    }
    else if (windowAspect < worldAspect)
    {
        viewportHeight = static_cast<int>(width / worldAspect);
        viewportY = (height - viewportHeight) / 2;
    }

    glViewport(viewportX, viewportY, viewportWidth, viewportHeight);

    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();

    // User ke ellipse ko logical coordinate system ke center me visible rakhna
    gluOrtho2D(worldLeft, worldRight, worldBottom, worldTop);

    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
}

// ESC key press karne par program close hoga
void keyboard(unsigned char key, int, int)
{
    if (key == 27)
        std::exit(0);
}

int main(int argc, char** argv)
{
    // Console se required input lena
    std::cout << "Enter center coordinates (xc yc): ";
    if (!(std::cin >> xc >> yc))
    {
        std::cerr << "Invalid center coordinates.\n";
        return 1;
    }

    std::cout << "Enter horizontal radius rx: ";
    if (!(std::cin >> rx))
    {
        std::cerr << "Invalid horizontal radius.\n";
        return 1;
    }

    std::cout << "Enter vertical radius ry: ";
    if (!(std::cin >> ry))
    {
        std::cerr << "Invalid vertical radius.\n";
        return 1;
    }

    // Radius zero ya negative hua to valid ellipse nahi banega
    if (rx <= 0 || ry <= 0)
    {
        std::cerr << "Both radii must be positive integers.\n";
        return 1;
    }

    // Ellipse ke around thoda extra margin dekar logical world set karna
    const int margin = std::max(25, std::max(rx, ry) / 4);
    worldLeft = xc - rx - margin;
    worldRight = xc + rx + margin;
    worldBottom = yc - ry - margin;
    worldTop = yc + ry + margin;

    // FreeGLUT initialize karna
    glutInit(&argc, argv);

    // RGB colour mode aur double buffering choose karna
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB);

    // Initial window size aur desktop position
    glutInitWindowSize(800, 600);
    glutInitWindowPosition(100, 80);

    // OpenGL window create karna
    glutCreateWindow("Midpoint Ellipse Drawing Algorithm");

    // White background aur visible pixel size
    glClearColor(1.0f, 1.0f, 1.0f, 1.0f);
    glPointSize(2.0f);

    // GLUT ko callback functions dena
    glutDisplayFunc(display);
    glutReshapeFunc(reshape);
    glutKeyboardFunc(keyboard);

    // Event loop start karna
    glutMainLoop();

    return 0;
}
