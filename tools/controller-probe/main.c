#include <SDL3/SDL.h>
#include <stdio.h>
#include <stdbool.h>
#include <string.h>

static void print_device(SDL_JoystickID id)
{
    SDL_GUID guid = SDL_GetJoystickGUIDForID(id);
    char guid_text[64] = {0};
    SDL_GUIDToString(guid, guid_text, sizeof(guid_text));
    const char *name = SDL_GetJoystickNameForID(id);
    const char *path = SDL_GetJoystickPathForID(id);
    Uint16 vendor = SDL_GetJoystickVendorForID(id);
    Uint16 product = SDL_GetJoystickProductForID(id);
    Uint16 version = SDL_GetJoystickProductVersionForID(id);
    SDL_JoystickType type = SDL_GetJoystickTypeForID(id);
    bool is_gamepad = SDL_IsGamepad(id);

    printf("\nDEVICE instance=%u\n", (unsigned)id);
    printf("  name=%s\n", name ? name : "(null)");
    printf("  path=%s\n", path ? path : "(null)");
    printf("  VID:PID=%04x:%04x version=%04x type=%d\n",
           vendor, product, version, (int)type);
    printf("  GUID=%s\n", guid_text);
    printf("  SDL_IsGamepad=%s\n", is_gamepad ? "true" : "false");

    SDL_Joystick *joy = SDL_OpenJoystick(id);
    if (joy) {
        printf("  raw-open=OK axes=%d buttons=%d hats=%d\n",
               SDL_GetNumJoystickAxes(joy), SDL_GetNumJoystickButtons(joy),
               SDL_GetNumJoystickHats(joy));
        SDL_CloseJoystick(joy);
    } else {
        printf("  raw-open=FAILED error=%s\n", SDL_GetError());
    }

    SDL_Gamepad *pad = NULL;
    if (is_gamepad) {
        pad = SDL_OpenGamepad(id);
        if (pad) {
            printf("  gamepad-open=OK name=%s\n",
                   SDL_GetGamepadName(pad) ? SDL_GetGamepadName(pad) : "(null)");
            char *mapping = SDL_GetGamepadMapping(pad);
            printf("  mapping=%s\n", mapping ? mapping : "(null)");
            SDL_free(mapping);
            SDL_CloseGamepad(pad);
        } else {
            printf("  gamepad-open=FAILED error=%s\n", SDL_GetError());
        }
    } else {
        printf("  gamepad-open=SKIPPED (SDL_IsGamepad=false)\n");
    }
}

int main(int argc, char **argv)
{
    const char *flydigi_hint = "0";
    if (argc > 1) {
        if (strcmp(argv[1], "--flydigi-hidapi=1") == 0) flydigi_hint = "1";
        else if (strcmp(argv[1], "--flydigi-hidapi=0") == 0) flydigi_hint = "0";
        else {
            printf("Usage: %s [--flydigi-hidapi=0|1]\\n", argv[0]);
            return 2;
        }
    }
    printf("EsVb SDL controller probe\n");
    printf("SDL compile=%d runtime=%d revision=%s\n",
           SDL_VERSION, SDL_GetVersion(), SDL_GetRevision());
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI, "1");
    SDL_SetHint(SDL_HINT_JOYSTICK_RAWINPUT, "0");
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI_XBOX, "1");
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI_FLYDIGI, flydigi_hint);

    if (!SDL_Init(SDL_INIT_JOYSTICK | SDL_INIT_GAMEPAD)) {
        printf("SDL_Init FAILED: %s\n", SDL_GetError());
        return 2;
    }

    int count = 0;
    SDL_JoystickID *ids = SDL_GetJoysticks(&count);
    printf("initial-joystick-count=%d\n", count);
    for (int i = 0; i < count; ++i) print_device(ids[i]);
    SDL_free(ids);

    puts("\nLive input monitor: press buttons/sticks; ESC or close window to exit.");
    puts("If no events appear, the device may still be listed above.");
    bool running = true;
    while (running) {
        SDL_Event event;
        while (SDL_PollEvent(&event)) {
            switch (event.type) {
            case SDL_EVENT_QUIT:
                running = false;
                break;
            case SDL_EVENT_JOYSTICK_ADDED:
                printf("EVENT JOYSTICK_ADDED instance=%u\n",
                       (unsigned)event.jdevice.which);
                print_device(event.jdevice.which);
                break;
            case SDL_EVENT_JOYSTICK_REMOVED:
                printf("EVENT JOYSTICK_REMOVED instance=%u\n",
                       (unsigned)event.jdevice.which);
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
    SDL_Quit();
    return 0;
}
