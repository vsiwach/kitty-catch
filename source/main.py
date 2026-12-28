import asyncio
import random
import sys
from pathlib import Path
import pygame

# On a website, the high score is saved in the browser instead of a file
on_web = sys.platform == "emscripten"
if on_web:
    from platform import window

    # iPhones keep sound off until a finger lifts off the screen.
    # This JavaScript turns the sound on when that happens.
    window.eval("""
        window.gameSounds = [];
        const OldAudio = window.AudioContext || window.webkitAudioContext;
        window.AudioContext = window.webkitAudioContext = class extends OldAudio {
            constructor(...options) {
                super(...options);
                window.gameSounds.push(this);
            }
        };
        const turnOnSound = () => {
            for (const sound of window.gameSounds) {
                if (sound.state !== "running" && sound.state !== "closed") {
                    sound.resume();
                }
            }
        };
        for (const action of ["touchend", "pointerup", "click", "keydown"]) {
            window.addEventListener(action, turnOnSound, true);
        }
    """)

pygame.init()
screen = pygame.display.set_mode((600, 400))
pygame.display.set_caption("Kitty Catch")
running = True

# The cat's starting position and speed
clock = pygame.time.Clock()
x = 270
y = 330
speed = 6

# The falling fish's starting position and speed
block_x = random.randint(0, 560)
block_y = 0
block_speed = 3
golden = False

# The jellyfish's starting position (it waits above the screen)
jelly_x = random.randint(0, 560)
jelly_y = random.randint(-400, -100)

# The score and lives, and the font used to show them
score = 0
high_score = 0
lives = 3
font = pygame.font.Font(None, 40)

# The start screen shows until this is True
started = False
title_font = pygame.font.Font(None, 90)

# Load the saved high score, if there is one
save_file = Path(__file__).with_name("high_score.txt")
if on_web:
    high_score = int(window.localStorage.getItem("kitty_catch_high_score") or 0)
elif save_file.exists():
    high_score = int(save_file.read_text())


def save_high_score():
    if on_web:
        window.localStorage.setItem("kitty_catch_high_score", str(high_score))
    else:
        save_file.write_text(str(high_score))


# Load the pictures
folder = Path(__file__).parent
cat_picture = pygame.image.load(folder / "cat.png")
fish_picture = pygame.image.load(folder / "fish.png")
golden_picture = pygame.image.load(folder / "golden_fish.png")
jelly_picture = pygame.image.load(folder / "jellyfish.png")
background_picture = pygame.image.load(folder / "background.png")

# Load the sounds
catch_sound = pygame.mixer.Sound(folder / "catch.ogg")
miss_sound = pygame.mixer.Sound(folder / "miss.ogg")


async def main():
    global running, x, score, high_score, lives, started
    global block_x, block_y, block_speed, golden
    global jelly_x, jelly_y

    while running:
        tapped = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                tapped = True

        # Move the cat with the arrow keys
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            x = x - speed
        if keys[pygame.K_RIGHT]:
            x = x + speed

        # Or touch the left or right side of the screen
        touching = pygame.mouse.get_pressed()[0]
        touch_x = pygame.mouse.get_pos()[0]
        if touching and touch_x < 300:
            x = x - speed
        if touching and touch_x >= 300:
            x = x + speed

        # On the start screen, press space or tap to start
        if keys[pygame.K_SPACE] or tapped:
            started = True

        # After a game over, press space or tap to play again
        if lives == 0 and (keys[pygame.K_SPACE] or tapped):
            score = 0
            lives = 3
            x = 270
            block_speed = 3
            jelly_y = random.randint(-400, -100)

        # Keep the cat on the screen
        if x < 0:
            x = 0
        if x > 540:
            x = 540

        # Make the fish fall, but only after starting and while there are lives left
        if started and lives > 0:
            block_y = block_y + block_speed
            jelly_y = jelly_y + block_speed + 1

        # If the fish gets past the bottom, lose a life
        if block_y > 400:
            lives = lives - 1
            miss_sound.play()
            block_y = 0
            block_x = random.randint(0, 560)
            golden = random.randint(1, 5) == 1

        # If the cat touches the fish, that's a catch!
        player = pygame.Rect(x, y, 60, 60)
        block = pygame.Rect(block_x, block_y, 40, 40)
        if player.colliderect(block):
            if golden:
                score = score + 5
            else:
                score = score + 1
            catch_sound.play()
            if score > high_score:
                high_score = score
                save_high_score()
            block_speed = block_speed + 0.25
            block_y = 0
            block_x = random.randint(0, 560)
            golden = random.randint(1, 5) == 1

        # If the jellyfish gets past the bottom, you dodged it!
        if jelly_y > 400:
            jelly_y = random.randint(-400, -100)
            jelly_x = random.randint(0, 560)

        # If the cat touches the jellyfish, lose a life
        jelly = pygame.Rect(jelly_x, jelly_y, 40, 40)
        if lives > 0 and player.colliderect(jelly):
            lives = lives - 1
            miss_sound.play()
            jelly_y = random.randint(-400, -100)
            jelly_x = random.randint(0, 560)

        # Draw everything
        screen.blit(background_picture, (0, 0))
        screen.blit(cat_picture, (x, y))
        screen.blit(jelly_picture, (jelly_x, jelly_y))
        if not started:
            title_picture = title_font.render("Kitty Catch", True, "orange")
            screen.blit(title_picture, (122, 110))
            move_picture = font.render("Use the arrow keys or touch the sides", True, "white")
            screen.blit(move_picture, (47, 200))
            start_picture = font.render("Press space or tap to start", True, "white")
            screen.blit(start_picture, (121, 240))
            watch_picture = font.render("Watch out for jellyfish!", True, "pink")
            screen.blit(watch_picture, (145, 280))
        elif golden:
            screen.blit(golden_picture, (block_x, block_y))
        else:
            screen.blit(fish_picture, (block_x, block_y))
        score_picture = font.render(f"Score: {score}", True, "white")
        screen.blit(score_picture, (10, 10))
        high_picture = font.render(f"Best: {high_score}", True, "white")
        screen.blit(high_picture, (250, 10))
        lives_picture = font.render(f"Lives: {lives}", True, "white")
        screen.blit(lives_picture, (480, 10))
        if lives == 0:
            over_picture = font.render("Game over!", True, "red")
            screen.blit(over_picture, (225, 180))
            again_picture = font.render("Press space or tap to play again", True, "white")
            screen.blit(again_picture, (82, 220))
        pygame.display.flip()
        clock.tick(60)
        await asyncio.sleep(0)  # let the browser have a turn

    pygame.quit()


asyncio.run(main())
