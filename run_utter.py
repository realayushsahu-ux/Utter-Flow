import sys

if __name__ == "__main__":
    if "--child" in sys.argv or "--no-guardian" in sys.argv:
        from utter.app import main          # the real app
        sys.exit(main())
    from utter.guardian import run          # keeps the app alive, restarts it if it closes by itself
    sys.exit(run())
