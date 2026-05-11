#!/bin/bash
conda activate database-helper
echo "Conda environment 'database-helper' activated."
echo "Current Python: $CONDA_PREFIX"
echo ""
echo "To start the backend server:"
echo "  cd backend"
echo "  python -m app.main"