#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${GREEN}Yudharka Test Runner${NC}"
echo -e "${BLUE}=====================${NC}"

# Default to running all tests
TEST_TYPE=${1:-all}

# Function to run backend tests
run_backend_tests() {
    echo -e "\n${YELLOW}Running Backend Tests...${NC}"
    
    # Check if we're in the right directory
    if [ ! -f "backend/requirements.txt" ]; then
        echo -e "${RED}Error: Must run from yudharka root directory${NC}"
        return 1
    fi
    
    # Navigate to backend directory
    cd backend
    
    # Check if virtual environment exists
    if [ ! -d "venv" ]; then
        echo -e "${YELLOW}Creating virtual environment...${NC}"
        python3 -m venv venv
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Install test dependencies
    pip install -q -r requirements.txt
    
    # Run pytest with coverage
    echo -e "${BLUE}Running pytest with coverage...${NC}"
    pytest --cov=app --cov-report=term-missing --cov-report=html --cov-fail-under=80 -v
    
    local test_result=$?
    
    if [ $test_result -eq 0 ]; then
        echo -e "${GREEN}✓ Backend tests passed!${NC}"
        echo -e "${YELLOW}Coverage report available at: backend/htmlcov/index.html${NC}"
    else
        echo -e "${RED}✗ Backend tests failed!${NC}"
    fi
    
    # Deactivate virtual environment
    deactivate
    
    # Return to root directory
    cd ..
    
    return $test_result
}

# Function to run frontend tests
run_frontend_tests() {
    echo -e "\n${YELLOW}Running Frontend Tests...${NC}"
    
    # Check if we're in the right directory
    if [ ! -f "frontend/package.json" ]; then
        echo -e "${RED}Error: Must run from yudharka root directory${NC}"
        return 1
    fi
    
    # Navigate to frontend directory
    cd frontend
    
    # Check if node_modules exists
    if [ ! -d "node_modules" ]; then
        echo -e "${YELLOW}Installing frontend dependencies...${NC}"
        npm install
    fi
    
    # Run vitest with coverage
    echo -e "${BLUE}Running vitest with coverage...${NC}"
    npm run test:coverage
    
    local test_result=$?
    
    if [ $test_result -eq 0 ]; then
        echo -e "${GREEN}✓ Frontend tests passed!${NC}"
        echo -e "${YELLOW}Coverage report available at: frontend/coverage/index.html${NC}"
    else
        echo -e "${RED}✗ Frontend tests failed!${NC}"
    fi
    
    # Return to root directory
    cd ..
    
    return $test_result
}

# Function to run linting
run_linting() {
    echo -e "\n${YELLOW}Running Linters...${NC}"
    
    # Backend linting
    echo -e "${BLUE}Running backend linting (black, pylint)...${NC}"
    cd backend
    source venv/bin/activate
    
    # Run black
    echo -e "${YELLOW}Running black...${NC}"
    black --check app tests
    local black_result=$?
    
    # Run pylint
    echo -e "${YELLOW}Running pylint...${NC}"
    pylint app
    local pylint_result=$?
    
    # Run mypy
    echo -e "${YELLOW}Running mypy...${NC}"
    mypy app
    local mypy_result=$?
    
    deactivate
    cd ..
    
    # Frontend linting
    echo -e "${BLUE}Running frontend linting (eslint, type-check)...${NC}"
    cd frontend
    
    # Run eslint
    echo -e "${YELLOW}Running eslint...${NC}"
    npm run lint
    local eslint_result=$?
    
    # Run type checking
    echo -e "${YELLOW}Running TypeScript type checking...${NC}"
    npm run type-check
    local tsc_result=$?
    
    cd ..
    
    # Check if all linting passed
    if [ $black_result -eq 0 ] && [ $pylint_result -eq 0 ] && [ $mypy_result -eq 0 ] && [ $eslint_result -eq 0 ] && [ $tsc_result -eq 0 ]; then
        echo -e "${GREEN}✓ All linting checks passed!${NC}"
        return 0
    else
        echo -e "${RED}✗ Some linting checks failed!${NC}"
        return 1
    fi
}

# Main script logic
case $TEST_TYPE in
    backend)
        run_backend_tests
        exit $?
        ;;
    frontend)
        run_frontend_tests
        exit $?
        ;;
    lint)
        run_linting
        exit $?
        ;;
    all)
        echo -e "${BLUE}Running all tests and checks...${NC}"
        
        backend_result=0
        frontend_result=0
        lint_result=0
        
        run_backend_tests
        backend_result=$?
        
        run_frontend_tests
        frontend_result=$?
        
        run_linting
        lint_result=$?
        
        echo -e "\n${BLUE}Test Summary:${NC}"
        echo -e "${BLUE}=============${NC}"
        
        if [ $backend_result -eq 0 ]; then
            echo -e "${GREEN}✓ Backend tests: PASSED${NC}"
        else
            echo -e "${RED}✗ Backend tests: FAILED${NC}"
        fi
        
        if [ $frontend_result -eq 0 ]; then
            echo -e "${GREEN}✓ Frontend tests: PASSED${NC}"
        else
            echo -e "${RED}✗ Frontend tests: FAILED${NC}"
        fi
        
        if [ $lint_result -eq 0 ]; then
            echo -e "${GREEN}✓ Linting: PASSED${NC}"
        else
            echo -e "${RED}✗ Linting: FAILED${NC}"
        fi
        
        # Exit with failure if any tests failed
        if [ $backend_result -ne 0 ] || [ $frontend_result -ne 0 ] || [ $lint_result -ne 0 ]; then
            echo -e "\n${RED}Some tests failed. Please fix the issues above.${NC}"
            exit 1
        else
            echo -e "\n${GREEN}All tests passed! 🎉${NC}"
            exit 0
        fi
        ;;
    *)
        echo -e "${RED}Unknown test type: $TEST_TYPE${NC}"
        echo -e "${YELLOW}Usage: ./run_tests.sh [all|backend|frontend|lint]${NC}"
        echo -e "  all      - Run all tests and linting (default)"
        echo -e "  backend  - Run only backend tests"
        echo -e "  frontend - Run only frontend tests"
        echo -e "  lint     - Run only linting checks"
        exit 1
        ;;
esac