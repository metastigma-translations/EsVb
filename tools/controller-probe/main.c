#include <SDL3/SDL.h>
#include <stdio.h>
#include <stdbool.h>
#include <string.h>

#define MAX_OPEN_DEVICES 32

typedef struct {
    SDL_JoystickID id;
    SDL_Joystick *joystick;
    SDL_Gamepad *gamepad;
} OpenDevice;

static OpenDevice g_open_devices[MAX_OPEN_DEVICES];
static int g_open_device_count;

static int find_open_device(SDL_JoystickID id)
{
    for (int i = 0; i < g_open_device_count; ++i) {
        if (g_open_devices[i].id == id) return i;
    }
    return -1;
}

static void close_device(SDL_JoystickID id)
{
    const int index = find_open_device(id);
    if (index < 0) return;

    if (g_open_devices[index].gamepad) {
        SDL_CloseGamepad(g_open_devices[index].gamepad);
    } else if (g_open_devices[index].joystick) {
        SDL_CloseJoystick(g_open_devices[index].joystick);
    }

    --g_open_device_count;
    if (index != g_open_device_count) {
        g_open_devices[index] = g_open_devices[g_open_device_count];
    }
    memset(&g_open_devices[g_open_device_count], 0,
           sizeof(g_open_devices[g_open_device_count]));
}

static void print_device(SDL_JoystickID id)
{
    if (find_open_device(id) >= 0) return;

    SDL_GUID guid = SDL_GetJoystickGUIDForID(id);
    char guid_text[64] = {0};
    SDL_GUIDToString(guid, guid_text, sizeof(guid_text));
    const char *name = SDL_GetJoystickNameForID(id);
    const char *path = SDL_GetJoystickPathForID(id);
    const Uint16 vendor = SDL_GetJoystickVendorForID(id);
    const Uint16 product = SDL_GetJoystickProductForID(id);
    const Uint16 version = SDL_GetJoystickProductVersionForID(id);
    const SDL_JoystickType type = SDL_GetJoystickTypeForID(id);
    const bool is_gamepad = SDL_IsGamepad(id);

    printf("\nDEVICE instance=%u\n", (unsigned)id);
    printf("  name=%s\n", name ? name : "(null)");
    printf("  path=%s\n", path ? path : "(null)");
    printf("  VID:PID=%04x:%04x version=%04x type=%d\n",
           vendor, product, version, (int)type);
    printf("  GUID=%s\n", guid_text);
    printf("  SDL_IsGamepad=%s\n", is_gamepad ? "true" : "false");

    if (g_open_device_count >= MAX_OPEN_DEVICES) {
        puts("  open=SKIPPED (probe device limit reached)");
        return;
    }

    OpenDevice opened = {0};
    opened.id = id;
    if (is_gamepad) {
        opened.gamepad = SDL_OpenGamepad(id);
        if (opened.gamepad) {
            opened.joystick = SDL_GetGamepadJoystick(opened.gamepad);
            printf("  gamepad-open=OK name=%s\n",
                   SDL_GetGamepadName(opened.gamepad)
                       ? SDL_GetGamepadName(opened.gamepad) : "(null)");
            char *mapping = SDL_GetGamepadMapping(opened.gamepad);
            printf("  mapping=%s\n", mapping ? mapping : "(null)");
            SDL_free(mapping);
        } else {
            printf("  gamepad-open=FAILED error=%s\n", SDL_GetError());
        }
    }

    if (!opened.gamepad) {
        opened.joystick = SDL_OpenJoystick(id);
        if (opened.joystick) {
            printf("  raw-open=OK axes=%d buttons=%d hats=%d\n",
                   SDL_GetNumJoystickAxes(opened.joystick),
                   SDL_GetNumJoystickButtons(opened.joystick),
                   SDL_GetNumJoystickHats(opened.joystick));
        } else {
            printf("  raw-open=FAILED error=%s\n", SDL_GetError());
            return;
        }
    } else {
        printf("  axes=%d buttons=%d hats=%d\n",
               SDL_GetNumJoystickAxes(opened.joystick),
               SDL_GetNumJoystickButtons(opened.joystick),
               SDL_GetNumJoystickHats(opened.joystick));
    }

    /* Keep the device open while monitoring, otherwise SDL emits no input events. */
    g_open_devices[g_open_device_count++] = opened;
}

int main(int argc, char **argv)
{
    setvbuf(stdout, NULL, _IONBF, 0);

    const char *flydigi_hint = "0";
    if (argc > 1) {
        if (strcmp(argv[1], "--flydigi-hidapi=1") == 0) flydigi_hint = "1";
        else if (strcmp(argv[1], "--flydigi-hidapi=0") == 0) flydigi_hint = "0";
        else {
            printf("Usage: %s [--flydigi-hidapi=0|1]\n", argv[0]);
            return 2;
        }
    }

    printf("EsVb SDL controller probe\n");
    printf("SDL compile=%d runtime=%d revision=%s\n",
           SDL_VERSION, SDL_GetVersion(), SDL_GetRevision());
    printf("SDL_JOYSTICK_HIDAPI_FLYDIGI=%s\n", flydigi_hint);

    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI, "1");
    SDL_SetHint(SDL_HINT_JOYSTICK_RAWINPUT, "0");
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI_XBOX, "1");
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI_STEAM, "1");
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI_FLYDIGI, flydigi_hint);

    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_JOYSTICK | SDL_INIT_GAMEPAD)) {
        printf("SDL_Init FAILED: %s\n", SDL_GetError());
        return 2;
    }

    SDL_Window *window = SDL_CreateWindow(
        "EsVb Controller Probe - press ESC or close this window to exit",
        760, 260, 0);
    if (!window) {
        printf("SDL_CreateWindow FAILED: %s\n", SDL_GetError());
        SDL_Quit();
        return 2;
    }

    SDL_SetJoystickEventsEnabled(true);
    SDL_SetGamepadEventsEnabled(true);

    int count = 0;
    SDL_JoystickID *ids = SDL_GetJoysticks(&count);
    printf("initial-joystick-count=%d\n", count);
    for (int i = 0; i < count; ++i) print_device(ids[i]);
    SDL_free(ids);

    puts("\nPress controller buttons / move sticks. Close the probe window or press ESC to exit.");
    puts("Leave this window focused or in the background; joystick background events are enabled.");

    bool running = true;
    while (running) {
        SDL_Event event;
        while (SDL_PollEvent(&event)) {
            switch (event.type) {
            case SDL_EVENT_QUIT:
                running = false;
                break;
            case SDL_EVENT_KEY_DOWN:
                if (event.key.key == SDLK_ESCAPE) running = false;
                break;
            case SDL_EVENT_JOYSTICK_ADDED:
                printf("EVENT JOYSTICK_ADDED instance=%u\n",
                       (unsigned)event.jdevice.which);
                print_device(event.jdevice.which);
                break;
            case SDL_EVENT_JOYSTICK_REMOVED:
                printf("EVENT JOYSTICK_REMOVED instance=%u\n",
                       (unsigned)event.jdevice.which);
                close_device(event.jdevice.which);
                break;
            case SDL_EVENT_GAMEPAD_ADDED:
                printf("EVENT GAMEPAD_ADDED instance=%u\n",
                       (unsigned)event.gdevice.which);
                print_device(event.gdevice.which);
                break;
            case SDL_EVENT_GAMEPAD_REMOVED:
                printf("EVENT GAMEPAD_REMOVED instance=%u\n",
                       (unsigned)event.gdevice.which);
                close_device(event.gdevice.which);
                break;
            case SDL_EVENT_JOYSTICK_BUTTON_DOWN:
            case SDL_EVENT_JOYSTICK_BUTTON_UP:
                printf("EVENT JOYSTICK_BUTTON type=%s instance=%u button=%u\n",
                       event.type == SDL_EVENT_JOYSTICK_BUTTON_DOWN ? "DOWN" : "UP",
                       (unsigned)event.jbutton.which, event.jbutton.button);
                break;
            case SDL_EVENT_JOYSTICK_AXIS_MOTION:
                if (event.jaxis.value > 12000 || event.jaxis.value < -12000)
                    printf("EVENT JOYSTICK_AXIS instance=%u axis=%u value=%d\n",
                           (unsigned)event.jaxis.which, event.jaxis.axis,
                           event.jaxis.value);
                break;
            case SDL_EVENT_JOYSTICK_HAT_MOTION:
                printf("EVENT JOYSTICK_HAT instance=%u hat=%u value=%u\n",
                       (unsigned)event.jhat.which, event.jhat.hat, event.jhat.value);
                break;
            case SDL_EVENT_GAMEPAD_BUTTON_DOWN:
            case SDL_EVENT_GAMEPAD_BUTTON_UP:
                printf("EVENT GAMEPAD_BUTTON type=%s instance=%u button=%d\n",
                       event.type == SDL_EVENT_GAMEPAD_BUTTON_DOWN ? "DOWN" : "UP",
                       (unsigned)event.gbutton.which, (int)event.gbutton.button);
                break;
            case SDL_EVENT_GAMEPAD_AXIS_MOTION:
                if (event.gaxis.value > 12000 || event.gaxis.value < -12000)
                    printf("EVENT GAMEPAD_AXIS instance=%u axis=%d value=%d\n",
                           (unsigned)event.gaxis.which, (int)event.gaxis.axis,
                           event.gaxis.value);
                break;
            default:
                break;
            }
        }
        SDL_Delay(8);
    }

    while (g_open_device_count > 0) {
        close_device(g_open_devices[g_open_device_count - 1].id);
    }
    SDL_DestroyWindow(window);
    SDL_Quit();
    return 0;
}
