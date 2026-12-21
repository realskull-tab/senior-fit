"""Daily fitness programs tailored for adults around 70 years old.

All movements are chair-friendly or low-impact, with balance and
joint-safety emphasized. This is general wellness guidance — not
medical advice. Encourage users to clear new routines with a doctor.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Exercise:
    name: str
    duration_sec: int
    reps: str
    how_to: str
    tip: str
    category: str  # balance | strength | stretch | cardio | breath


@dataclass(frozen=True)
class DayProgram:
    title: str
    focus: str
    summary: str
    warm_up_sec: int
    cool_down_sec: int
    exercises: tuple[Exercise, ...]


PROGRAMS: dict[int, DayProgram] = {
    # Monday
    0: DayProgram(
        title="Balance & Steady Steps",
        focus="Balance",
        summary="Build confidence on your feet with slow, supported balance work.",
        warm_up_sec=180,
        cool_down_sec=180,
        exercises=(
            Exercise(
                "Seated March",
                60,
                "1 minute",
                "Sit tall in a sturdy chair. Lift one knee, then the other, "
                "like gentle marching. Keep breathing easy.",
                "Hold the chair sides if you feel unsteady.",
                "cardio",
            ),
            Exercise(
                "Heel-to-Toe Stand (Support)",
                45,
                "30–45 sec each side",
                "Stand beside a counter or chair. Place one foot directly "
                "in front of the other. Hold lightly for support.",
                "Look at a fixed point ahead — not at your feet.",
                "balance",
            ),
            Exercise(
                "Side Leg Raises",
                60,
                "8–10 each leg",
                "Hold a chair back. Lift one leg out to the side slowly, "
                "toe pointing forward. Lower with control.",
                "Keep hips level; small range is fine.",
                "strength",
            ),
            Exercise(
                "Weight Shifts",
                60,
                "10 each side",
                "Feet hip-width apart. Shift weight slowly onto one foot, "
                "pause, then onto the other. Use support as needed.",
                "Feel both feet grounded before you shift.",
                "balance",
            ),
            Exercise(
                "Ankle Circles",
                45,
                "8 each direction",
                "Seated or standing with support. Lift one foot and draw "
                "slow circles with your ankle.",
                "Move only as far as comfortable — no forcing.",
                "stretch",
            ),
            Exercise(
                "Box Breathing",
                60,
                "4 rounds",
                "Inhale 4 counts, hold 4, exhale 4, hold 4. Soft belly.",
                "If holding breath feels hard, skip the holds.",
                "breath",
            ),
        ),
    ),
    # Tuesday
    1: DayProgram(
        title="Upper Body Gentle Strength",
        focus="Strength",
        summary="Wake up arms, shoulders, and posture with light resistance.",
        warm_up_sec=180,
        cool_down_sec=180,
        exercises=(
            Exercise(
                "Shoulder Rolls",
                45,
                "10 forward, 10 back",
                "Sit or stand tall. Roll shoulders up, back, and down slowly.",
                "Keep the neck soft — no shrugging hard.",
                "stretch",
            ),
            Exercise(
                "Wall Push-Ups",
                60,
                "8–12",
                "Hands on wall at chest height. Step back slightly. Bend "
                "elbows to bring chest toward wall, then press away.",
                "Feet farther = harder. Start close.",
                "strength",
            ),
            Exercise(
                "Seated Arm Raises",
                60,
                "10",
                "Hold light weights or water bottles (or empty hands). "
                "Raise arms forward to shoulder height, lower slowly.",
                "Stop below shoulder height if it bothers you.",
                "strength",
            ),
            Exercise(
                "Seated Rows (Band or Towel)",
                60,
                "10",
                "Hold a towel or band. Pull elbows back as if rowing, "
                "squeeze shoulder blades, then release.",
                "Imagine tucking elbows into your back pockets.",
                "strength",
            ),
            Exercise(
                "Wrist & Finger Flex",
                45,
                "8 each way",
                "Extend one arm. Gently bend wrist up and down, then open "
                "and close the hand.",
                "Helpful if hands feel stiff in the morning.",
                "stretch",
            ),
            Exercise(
                "Chest Opener Stretch",
                45,
                "20–30 sec",
                "Clasp hands behind back (or hold chair back) and gently "
                "open the chest. Soften the shoulders.",
                "Breathe into the front of the ribs.",
                "stretch",
            ),
        ),
    ),
    # Wednesday
    2: DayProgram(
        title="Flexibility & Ease",
        focus="Flexibility",
        summary="Loosen stiff joints and calm the nervous system.",
        warm_up_sec=120,
        cool_down_sec=180,
        exercises=(
            Exercise(
                "Neck Side Tilts",
                45,
                "4 each side",
                "Sit tall. Tip ear toward shoulder without lifting the "
                "shoulder. Hold briefly, switch sides.",
                "Never tip the head back aggressively.",
                "stretch",
            ),
            Exercise(
                "Seated Cat-Cow",
                60,
                "8–10",
                "Hands on thighs. Arch gently (cow), then round the back "
                "(cat). Move with the breath.",
                "Small motions beat big forced ones.",
                "stretch",
            ),
            Exercise(
                "Seated Hamstring Reach",
                60,
                "20–30 sec each",
                "Extend one leg, heel on floor. Hinge from hips and reach "
                "toward the shin — stop when you feel a mild stretch.",
                "Keep the back long; don't bounce.",
                "stretch",
            ),
            Exercise(
                "Seated Hip Opener",
                60,
                "20–30 sec each",
                "Cross ankle over opposite knee if comfortable, or rest "
                "ankle on shin. Sit tall and breathe.",
                "Skip the cross if knees complain — keep the foot on the floor or rest the ankle on your shin.",
                "stretch",
            ),
            Exercise(
                "Seated Twist",
                45,
                "4 each side",
                "Hold the chair. Rotate gently through the mid-back. "
                "Look over the shoulder.",
                "Twist from the ribs, not by yanking the neck.",
                "stretch",
            ),
            Exercise(
                "Calm Breathing",
                90,
                "1.5 minutes",
                "One hand on belly. Inhale through nose, feel belly rise; "
                "exhale slowly through pursed lips.",
                "Longer exhales help you settle.",
                "breath",
            ),
        ),
    ),
    # Thursday
    3: DayProgram(
        title="Lower Body Strength",
        focus="Strength",
        summary="Support walking, stairs, and getting up from chairs.",
        warm_up_sec=180,
        cool_down_sec=180,
        exercises=(
            Exercise(
                "Ankle Pumps",
                45,
                "15 each foot",
                "Seated. Point and flex each foot slowly to wake circulation.",
                "Great before standing work.",
                "cardio",
            ),
            Exercise(
                "Sit-to-Stand",
                75,
                "6–10",
                "Sit near the front of a sturdy chair. Stand up without "
                "using hands if you can, then sit slowly.",
                "Use hands on the chair if needed — that's fine.",
                "strength",
            ),
            Exercise(
                "Mini Squats (Chair Assist)",
                60,
                "8",
                "Hold chair back. Soften knees a little, then stand tall. "
                "Only go as deep as feels safe.",
                "Knees track over toes; heels stay down.",
                "strength",
            ),
            Exercise(
                "Calf Raises",
                60,
                "10–12",
                "Hold support. Rise onto toes, pause, lower slowly.",
                "Do one foot at a time only if balance is solid.",
                "strength",
            ),
            Exercise(
                "Seated Knee Extensions",
                60,
                "10 each leg",
                "Straighten one knee, squeeze the thigh, hold 2 seconds, "
                "lower with control.",
                "Don't lock the knee hard at the top.",
                "strength",
            ),
            Exercise(
                "Standing Hip Extension",
                45,
                "8 each leg",
                "Hold chair. Move one leg straight back without arching "
                "the lower back. Return slowly.",
                "Think long spine, small lift.",
                "strength",
            ),
        ),
    ),
    # Friday
    4: DayProgram(
        title="Walk & Mobility Day",
        focus="Cardio",
        summary="Light cardio plus joint mobility to keep energy up.",
        warm_up_sec=120,
        cool_down_sec=180,
        exercises=(
            Exercise(
                "March in Place",
                90,
                "1.5 minutes",
                "Lift knees comfortably. Swing arms gently. Hold a counter "
                "if you prefer.",
                "Talk-test: you should still chat easily.",
                "cardio",
            ),
            Exercise(
                "Arm Circles",
                45,
                "8 each way",
                "Small forward circles, then backward. Soft elbows.",
                "Shrink the circle if shoulders feel cranky.",
                "stretch",
            ),
            Exercise(
                "Side Steps",
                60,
                "8 each way",
                "Step side-to-side along a counter or clear wall for support.",
                "Clear rugs and cords first.",
                "cardio",
            ),
            Exercise(
                "Seated Torso Circles",
                45,
                "5 each way",
                "Hands on thighs. Draw slow circles with the ribs.",
                "Stay pain-free through the low back.",
                "stretch",
            ),
            Exercise(
                "Indoor Walking Bout",
                180,
                "3 minutes",
                "Walk hallway loops or around a room at an easy pace. "
                "Pause and rest anytime.",
                "Wear supportive shoes even indoors.",
                "cardio",
            ),
            Exercise(
                "Recovery Breathing",
                60,
                "1 minute",
                "Sit. Inhale 3, exhale 5. Soften jaw and shoulders.",
                "Sip water after this block.",
                "breath",
            ),
        ),
    ),
    # Saturday
    5: DayProgram(
        title="Full-Body Light Circuit",
        focus="Mixed",
        summary="A gentle mix of strength, balance, and mobility.",
        warm_up_sec=180,
        cool_down_sec=180,
        exercises=(
            Exercise(
                "Seated March + Arms",
                60,
                "1 minute",
                "March seated while softly punching forward, alternating arms.",
                "Keep punches slow — no jerking.",
                "cardio",
            ),
            Exercise(
                "Sit-to-Stand",
                60,
                "6–8",
                "Stand and sit with control. Hands optional for support.",
                "Quality over quantity.",
                "strength",
            ),
            Exercise(
                "Wall Push-Ups",
                60,
                "8",
                "Press away from the wall with steady breath.",
                "Elbows slightly below shoulder line.",
                "strength",
            ),
            Exercise(
                "Single-Leg Stand (Support)",
                45,
                "20–30 sec each",
                "Hold a chair. Lift one foot slightly. Stand tall.",
                "Toe tap down anytime you wobble.",
                "balance",
            ),
            Exercise(
                "Standing Side Reach",
                45,
                "4 each side",
                "Reach one arm overhead and lean gently to the opposite side.",
                "Keep both feet planted.",
                "stretch",
            ),
            Exercise(
                "Gratitude Breath",
                60,
                "6 slow breaths",
                "Inhale ease, exhale tension. Soft smile optional.",
                "Finish proud — you showed up.",
                "breath",
            ),
        ),
    ),
    # Sunday
    6: DayProgram(
        title="Restorative Sunday",
        focus="Recovery",
        summary="Easy movement and breathing so Monday feels fresh.",
        warm_up_sec=60,
        cool_down_sec=120,
        exercises=(
            Exercise(
                "Easy Seated March",
                45,
                "45 seconds",
                "Very light marching to wake the body.",
                "Optional: skip and start with stretches.",
                "cardio",
            ),
            Exercise(
                "Neck & Shoulder Soften",
                60,
                "1 minute",
                "Slow rolls and side tilts. Unclench the jaw.",
                "Stop at any dizzy feeling; look forward.",
                "stretch",
            ),
            Exercise(
                "Seated Forward Fold (Soft)",
                45,
                "20–30 sec",
                "Hinge forward with a long back, hands resting on thighs "
                "or shins. Let the head hang heavy.",
                "Come up slowly to avoid lightheadedness.",
                "stretch",
            ),
            Exercise(
                "Figure-4 Hip Stretch",
                60,
                "20–30 sec each",
                "Ankle on opposite knee or shin. Sit tall and breathe.",
                "Support the lifted leg with a hand if needed.",
                "stretch",
            ),
            Exercise(
                "Ankle & Wrist Circles",
                45,
                "8 each",
                "Gentle circles to keep joints happy on rest day.",
                "Do both directions.",
                "stretch",
            ),
            Exercise(
                "Long Exhale Meditation",
                120,
                "2 minutes",
                "Eyes closed or soft gaze. Inhale 3, exhale 6. Rest.",
                "This counts as training for calm.",
                "breath",
            ),
        ),
    ),
}

SAFETY_TIPS = (
    "Check with a doctor before starting if you have heart issues, "
    "dizziness, recent surgery, or uncontrolled blood pressure.",
    "Stop immediately for chest pain, severe shortness of breath, "
    "sudden dizziness, or sharp joint pain.",
    "Use a sturdy chair without wheels. Clear the floor of rugs and cords.",
    "Wear supportive, non-slip shoes. Have water nearby.",
    "Move in a pain-free range. Mild effort is the goal — not strain.",
    "Breathe steadily; never hold your breath during strength moves.",
    "If balance feels shaky, keep one hand on a counter the whole time.",
)

HYDRATION_CUES = (
    "Sip water before you begin.",
    "Take a small drink between exercises.",
    "Another glass after you finish keeps joints happier.",
)

CATEGORY_COLORS = {
    "balance": "#2A6F6A",
    "strength": "#3D6B8C",
    "stretch": "#6B7C3E",
    "cardio": "#A65D3F",
    "breath": "#5B4E7A",
}


def program_for_weekday(weekday: int) -> DayProgram:
    """Return the program for Monday=0 … Sunday=6."""
    return PROGRAMS[weekday % 7]


def total_active_seconds(program: DayProgram) -> int:
    return (
        program.warm_up_sec
        + sum(ex.duration_sec for ex in program.exercises)
        + program.cool_down_sec
    )
