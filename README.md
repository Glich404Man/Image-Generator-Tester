🖼️ Image Generator Tester (IGT)
Version: 1.0.2
Image Generator Tester (IGT) is a convenient desktop application with a graphical interface for testing and generating images using Stable Diffusion. The program works even without an installed model—in demo mode, it creates colorful gradients based on your text query.

✨ Key Features
📝 Text Generation: Turn a text description (prompt) into an image.

⚙️ Flexible Settings: Control image size, number of steps, CFG scale, and seed.

🌄 Built-in Gallery: View, manage, and open generated images directly in the application.

💾 Autosave: All images are automatically saved to the generated_images folder with metadata (prompt, seed, parameters).

🎨 Modern interface: Dark theme, smooth animations, rounded buttons, and a clear layout.

🔧 Two operating modes:

Full mode: Requires a Stable Diffusion model in .gguf format.

Demo mode: Works immediately after launch, generating gradients for interface testing.

📦 Installation and Run (Source Code)
Requirements
Python 3.8 or higher

Operating System: Windows, macOS, or Linux

Step 1: Clone the repository
bash
git clone https://github.com/Glich404Man/image-generator-tester.git
cd image-generator-tester
Step 2: Install Dependencies
bash
pip install pillow tkinter stable-diffusion-cpp
Note: If tkinter is not installed via pip, install it using your system package manager (e.g., sudo apt-get install python3-tk on Ubuntu).

Step 3: (Optional) Download the Model
To use the full functionality, rather than the demo mode:

Download the Stable Diffusion model in .gguf format (e.g., stable-diffusion-v1-5-pruned-emaonly-Q4_0.gguf).

Place the model file in the models folder at the root of the project (it will be created automatically the first time you run it).

Specify the path to the model in the Settings tab of the application.

Step 4: Running the Application
bash
python main.py
🚀 Usage
Generate Tab:

Enter a text query (e.g., "a cute robot, cinematic lighting").

Configure the parameters (width, height, and steps).

Click Generate Image.

Gallery Tab:

View all generated images as thumbnails.

Click a thumbnail to view it full-size.

Use the Open Folder button to open the image folder in File Explorer.

Settings Tab:

Specify the path to the model file to use Stable Diffusion.

Configure the number of threads for generation.

Enable/disable autosave and notifications.

📁 Project Structure
text
Image-Generator-Tester/
├── main.py # Main application file
├── README.md # This file
├── config.json # Saved settings (automatically created)
├── images/ # Folder for generated images
├── models/ # Folder for Stable Diffusion models (.gguf)
└── icon.ico # Application icon

There is currently no EXE version of the application!

⚠️ Known Issues
When first launched in full mode, loading the model may take some time.

A model is not required for demo mode—the application will create test gradient images.

It is recommended to use a model with Q4_0 or Q5_K_M quantization for a balance between quality and speed.

🤝 Contribute to the project
If you want to improve Image Generator Tester:

Fork the repository.

Create a branch for your feature (git checkout -b feature/AmazingFeature).

Commit your changes (git commit -m 'Add some AmazingFeature').

Push to the branch (git push origin feature/AmazingFeature).

Open a Pull Request.

📄 License
This project is licensed under the MIT License. See the LICENSE file for details.

Image Generator Tester is a simple and intuitive tool for experimenting with image generation. If you have questions or suggestions, create an issue in the project repository. Happy creating! 🎨
