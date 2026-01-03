% First, run the script to load the calibration parameters
run('Calib_Results.m');

% Choose one of your original calibration images
img_original = imread('images/IMG20250416182527.jpg');

% Create camera intrinsics object
cameraParams = cameraParameters('IntrinsicMatrix', [fc(1), 0, 0; 0, fc(2), 0; cc(1), cc(2), 1], ...
                               'RadialDistortion', kc(1:2)', ...
                               'TangentialDistortion', kc(3:4)');

% Undistort the image
img_undistorted = undistortImage(img_original, cameraParams);

% Display before and after images side by side
figure;
subplot(1,2,1);
imshow(img_original);
title('Before Calibration (Original Image)');

subplot(1,2,2);
imshow(img_undistorted);
title('After Calibration (Undistorted Image)');

% Save the figure for your report
saveas(gcf, 'calibration_before_after.png');