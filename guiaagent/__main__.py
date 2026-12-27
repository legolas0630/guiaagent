if __package__:
    from .cli import main
else:  # PyInstaller executes this file as __main__ in some builds.
    from guiaagent.cli import main

if __name__ == "__main__":
    main()