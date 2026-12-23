package org.chromium.chrome.browser;

public final class ArcPhonePullRevealProbe {
    private static void expect(boolean condition) {
        if (!condition) throw new AssertionError("Unexpected overscroll transition");
    }

    public static void main(String[] args) {
        int[] reveals = {0};
        ArcPhonePullReveal motion = new ArcPhonePullReveal(() -> reveals[0]++);
        motion.start(2);
        expect(motion.pull(46) == 0 && reveals[0] == 0);
        expect(motion.pull(2) == 0 && reveals[0] == 1);
        expect(motion.fraction() == .375f && motion.shouldLatch());
        motion.pull(-12);
        expect(motion.shouldLatch());
        motion.pull(-20);
        expect(!motion.shouldLatch());
        expect(!motion.release(true) && motion.fraction() == 0);

        motion.start(2);
        expect(motion.pull(150) == 22 && motion.fraction() == 1f && motion.shouldLatch());
        expect(motion.pull(-10) == -10);
        expect(motion.release(true));

        motion.start(1);
        expect(motion.pull(90) == 26);
        expect(!motion.release(false));
        expect(motion.pull(90) == 0);

        motion.start(1);
        motion.reset();
        expect(motion.pull(90) == 0 && !motion.release(true));
        expect(reveals[0] == 3);
    }
}
