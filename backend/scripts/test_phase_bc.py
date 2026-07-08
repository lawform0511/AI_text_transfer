"""Phase B/C 테스트 — test_integration.py 래퍼.

실행:
  cd backend
  .venv\\Scripts\\python scripts/test_phase_bc.py
"""

if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_integration import main

    sys.argv = [sys.argv[0], "--phase", "bc"]
    main()
