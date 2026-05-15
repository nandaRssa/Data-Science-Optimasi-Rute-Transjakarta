"""
Main Orchestrator for Smart Transjakarta Route Optimization System
Demonstrates the complete pipeline and provides management utilities
"""

import subprocess
import sys
import argparse
import os
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).parent

def print_banner():
    """Display welcome banner"""
    print("\n" + "="*70)
    print("🚌 SMART TRANSJAKARTA ROUTE OPTIMIZATION SYSTEM".center(70))
    print("="*70)
    print("\nVersion: 1.0.0")
    print("Status: Production Ready ✅\n")

def print_menu():
    """Display main menu"""
    print("\n" + "-"*70)
    print("MAIN MENU".center(70))
    print("-"*70)
    print("\n1. 📚 Run Jupyter Notebooks (Learning & Development)")
    print("2. 🎨 Run Streamlit Dashboard (User Interface)")
    print("3. 🔌 Run FastAPI Backend (REST API)")
    print("4. 📋 View Project Documentation")
    print("5. 🧪 Run Tests & Validation")
    print("6. ✨ Quick Start (All Components)")
    print("7. ℹ️  System Information")
    print("8. 🏁 Exit")
    print("\n" + "-"*70 + "\n")

def run_notebooks():
    """Run Jupyter Notebook server"""
    print("\n📚 Starting Jupyter Notebook Server...")
    print("-" * 70)
    print("Access at: http://localhost:8888")
    print("Run notebooks in order: 01 → 02 → 03 → 04 → 05 → 06 → 07 → 08")
    print("-" * 70 + "\n")
    
    try:
        os.chdir(PROJECT_ROOT)
        subprocess.run([sys.executable, "-m", "jupyter", "notebook"], check=False)
    except KeyboardInterrupt:
        print("\n✅ Jupyter server stopped.")
    except Exception as e:
        print(f"❌ Error: {e}")

def run_streamlit():
    """Run Streamlit Dashboard"""
    print("\n🎨 Starting Streamlit Dashboard...")
    print("-" * 70)
    print("Access at: http://localhost:8501")
    print("Press Ctrl+C to stop")
    print("-" * 70 + "\n")
    
    try:
        os.chdir(PROJECT_ROOT / "streamlit_app")
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", "app.py"],
            check=False
        )
    except KeyboardInterrupt:
        print("\n✅ Streamlit app stopped.")
    except Exception as e:
        print(f"❌ Error: {e}")

def run_fastapi():
    """Run FastAPI Backend"""
    print("\n🔌 Starting FastAPI Backend...")
    print("-" * 70)
    print("Access at: http://localhost:8000")
    print("API Docs: http://localhost:8000/docs")
    print("Press Ctrl+C to stop")
    print("-" * 70 + "\n")
    
    try:
        os.chdir(PROJECT_ROOT / "api")
        subprocess.run(
            [sys.executable, "-m", "uvicorn", "main:app", "--reload", 
             "--host", "0.0.0.0", "--port", "8000"],
            check=False
        )
    except KeyboardInterrupt:
        print("\n✅ FastAPI server stopped.")
    except Exception as e:
        print(f"❌ Error: {e}")

def show_documentation():
    """Display project documentation"""
    print("\n" + "="*70)
    print("PROJECT DOCUMENTATION".center(70))
    print("="*70 + "\n")
    
    readme_path = PROJECT_ROOT / "README.md"
    if readme_path.exists():
        with open(readme_path, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.split('\n')
            # Display first 50 lines
            for i, line in enumerate(lines[:50]):
                print(line)
        print(f"\n... (see README.md for full documentation)\n")
    else:
        print("❌ README.md not found")

def run_validation():
    """Run system validation tests"""
    print("\n🧪 Running System Validation...")
    print("="*70 + "\n")
    
    tests_passed = 0
    tests_total = 7
    
    # Test 1: Models exist
    print("Test 1: Checking if models exist...")
    models_exist = all([
        (PROJECT_ROOT / 'models' / f).exists() 
        for f in ['model_clf_crowding.pkl', 'model_reg_traveltime.pkl', 
                  'route_graph.pkl', 'stop_coordinates.pkl']
    ])
    print(f"  {'✅' if models_exist else '❌'} Model files: {'Found' if models_exist else 'Missing'}")
    tests_passed += models_exist
    
    # Test 2: Data exists
    print("\nTest 2: Checking if data files exist...")
    data_exists = (PROJECT_ROOT / 'data' / 'dfTransjakarta.csv').exists()
    print(f"  {'✅' if data_exists else '❌'} Data file: {'Found' if data_exists else 'Missing'}")
    tests_passed += data_exists
    
    # Test 3: Utils module
    print("\nTest 3: Checking utils module...")
    try:
        sys.path.insert(0, str(PROJECT_ROOT))
        from utils.route_optimizer import load_models
        print(f"  ✅ Utils module: Loadable")
        tests_passed += 1
    except Exception as e:
        print(f"  ❌ Utils module: Error ({e})")
    
    # Test 4: Notebooks exist
    print("\nTest 4: Checking notebooks...")
    notebooks = list((PROJECT_ROOT / 'notebooks').glob('*.ipynb'))
    notebooks_found = len(notebooks)
    print(f"  {'✅' if notebooks_found == 8 else '⚠️'} Notebooks: Found {notebooks_found}/8")
    tests_passed += (notebooks_found == 8)
    
    # Test 5: Streamlit app
    print("\nTest 5: Checking Streamlit app...")
    streamlit_exists = (PROJECT_ROOT / 'streamlit_app' / 'app.py').exists()
    print(f"  {'✅' if streamlit_exists else '❌'} Streamlit app: {'Found' if streamlit_exists else 'Missing'}")
    tests_passed += streamlit_exists
    
    # Test 6: FastAPI app
    print("\nTest 6: Checking FastAPI app...")
    fastapi_exists = (PROJECT_ROOT / 'api' / 'main.py').exists()
    print(f"  {'✅' if fastapi_exists else '❌'} FastAPI app: {'Found' if fastapi_exists else 'Missing'}")
    tests_passed += fastapi_exists
    
    # Test 7: Requirements
    print("\nTest 7: Checking requirements...")
    requirements_exists = (PROJECT_ROOT / 'requirements.txt').exists()
    print(f"  {'✅' if requirements_exists else '❌'} Requirements.txt: {'Found' if requirements_exists else 'Missing'}")
    tests_passed += requirements_exists
    
    # Summary
    print("\n" + "="*70)
    print(f"VALIDATION SUMMARY: {tests_passed}/{tests_total} tests passed")
    if tests_passed == tests_total:
        print("✅ System is ready for deployment!")
    else:
        print(f"⚠️  {tests_total - tests_passed} test(s) failed. Please check missing files.")
    print("="*70 + "\n")

def show_system_info():
    """Display system information"""
    print("\n" + "="*70)
    print("SYSTEM INFORMATION".center(70))
    print("="*70 + "\n")
    
    info = {
        'Project': 'Smart Transjakarta Route Optimization',
        'Version': '1.0.0',
        'Status': 'Production Ready ✅',
        'Python Version': f'{sys.version.split()[0]}',
        'Project Root': str(PROJECT_ROOT),
        'Notebooks': '8 (01-08)',
        'Models': '2 (Classification + Regression)',
        'Algorithms': 'A* + Dijkstra',
        'API Framework': 'FastAPI',
        'Dashboard': 'Streamlit',
        'Features': '10 (ML input features)',
    }
    
    for key, value in info.items():
        print(f"  {key:.<40} {value}")
    
    print("\n" + "="*70)
    print("COMPONENTS STATUS".center(70))
    print("="*70)
    
    components = {
        'Notebooks': (PROJECT_ROOT / 'notebooks' / '01_business_understanding.ipynb').exists(),
        'Utils Module': (PROJECT_ROOT / 'utils' / 'route_optimizer.py').exists(),
        'Streamlit App': (PROJECT_ROOT / 'streamlit_app' / 'app.py').exists(),
        'FastAPI Backend': (PROJECT_ROOT / 'api' / 'main.py').exists(),
        'Documentation': (PROJECT_ROOT / 'README.md').exists(),
    }
    
    for component, exists in components.items():
        status = "✅ Ready" if exists else "❌ Missing"
        print(f"  {component:.<40} {status}")
    
    print("\n")

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Smart Transjakarta Route Optimization System - Control Panel'
    )
    parser.add_argument(
        '--mode',
        choices=['notebook', 'streamlit', 'fastapi', 'all', 'validate', 'info'],
        help='Run in specific mode'
    )
    
    args = parser.parse_args()
    
    print_banner()
    
    if args.mode:
        if args.mode == 'notebook':
            run_notebooks()
        elif args.mode == 'streamlit':
            run_streamlit()
        elif args.mode == 'fastapi':
            run_fastapi()
        elif args.mode == 'validate':
            run_validation()
        elif args.mode == 'info':
            show_system_info()
        elif args.mode == 'all':
            print("⚠️  Multi-mode execution requires separate terminals.")
            print("Run these commands in separate terminals:")
            print("\n  Terminal 1: python main.py --mode notebook")
            print("  Terminal 2: python main.py --mode streamlit")
            print("  Terminal 3: python main.py --mode fastapi\n")
    else:
        # Interactive menu
        while True:
            print_menu()
            choice = input("Enter your choice (1-8): ").strip()
            
            if choice == '1':
                run_notebooks()
            elif choice == '2':
                run_streamlit()
            elif choice == '3':
                run_fastapi()
            elif choice == '4':
                show_documentation()
            elif choice == '5':
                run_validation()
            elif choice == '6':
                print("\n⚠️  Multi-component startup requires separate terminals:")
                print("\n  1. Open Terminal 1 and run: python main.py --mode notebook")
                print("  2. Open Terminal 2 and run: python main.py --mode streamlit")
                print("  3. Open Terminal 3 and run: python main.py --mode fastapi\n")
            elif choice == '7':
                show_system_info()
            elif choice == '8':
                print("\n👋 Thank you for using Smart Transjakarta!")
                print("Goodbye! 🚌\n")
                break
            else:
                print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Application interrupted. Goodbye!\n")
    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        sys.exit(1)
