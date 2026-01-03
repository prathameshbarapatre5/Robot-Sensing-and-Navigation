% EECE 5554 Lab 5: LSC Mural Panorama Using Harris Detector
% This script creates a panoramic mosaic of the LSC mural images
% using the Harris corner detector for feature extraction
% with improved error handling

%% 1. Set up paths and files
addpath('.'); % Add current directory to path

% Define LSC image directory - update this path to your image location
lscDir = 'C:/Users/prath/OneDrive/Documents/MATLAB/Lab 5/Dataset/LSCImages';

%% 2. Load and organize images
% Get list of image files
imageFiles = dir(fullfile(lscDir, '*.jpeg')); 
numImages = length(imageFiles);
fprintf('Found %d images in directory\n', numImages);

if numImages < 2
    error('At least 2 images are required to create a panorama. Please check the directory path.');
end

% Sort images by their numeric part to ensure proper sequence
fileNames = {imageFiles.name};
numericParts = zeros(1, numImages);
for i = 1:numImages
    % Extract the numeric part from filenames like "img1.jpeg"
    numStr = regexp(fileNames{i}, '\d+', 'match');
    if ~isempty(numStr)
        numericParts(i) = str2double(numStr{1});
    end
end
[~, sortIdx] = sort(numericParts);
imageFiles = imageFiles(sortIdx);

% Display sorted files
fprintf('Processing images in order:\n');
for i = 1:numImages
    fprintf('  %d: %s\n', i, imageFiles(i).name);
end

% Read all images
images = cell(1, numImages);
grayImages = cell(1, numImages);
for i = 1:numImages
    filename = fullfile(lscDir, imageFiles(i).name);
    fprintf('Reading image %d: %s\n', i, filename);
    images{i} = imread(filename);
    
    % Convert to grayscale for feature detection
    grayImages{i} = rgb2gray(images{i});
end

%% 3. Harris Corner Detection with improved parameters
% Since we're having issues with corner detection, try with more sensitive parameters
% Parameters for Harris corner detector - start with more sensitive settings
minQuality = 0.001;  % Lower threshold to detect more corners
filterSize = 5;      % Larger filter size for better detection

% Initialize feature arrays for visualization
allCorners = cell(1, numImages);
cornerCounts = zeros(1, numImages);

% First, try to detect corners with the initial parameters
fprintf('Detecting Harris corners with minQuality = %.4f, filterSize = %d\n', minQuality, filterSize);
for i = 1:numImages
    corners = detectHarrisFeatures(grayImages{i}, 'MinQuality', minQuality, 'FilterSize', filterSize);
    allCorners{i} = corners;
    cornerCounts(i) = corners.Count;
    fprintf('  Image %d: %d corners detected\n', i, corners.Count);
    
    % If too few corners are detected, try with more sensitive parameters
    if corners.Count < 10
        fprintf('    Too few corners detected. Trying with more sensitive parameters...\n');
        minQuality = minQuality / 10;  % Make 10x more sensitive
        corners = detectHarrisFeatures(grayImages{i}, 'MinQuality', minQuality, 'FilterSize', filterSize);
        allCorners{i} = corners;
        cornerCounts(i) = corners.Count;
        fprintf('    After adjustment: %d corners detected\n', corners.Count);
    end
end

% Display some sample images with detected corners
figure;
for i = 1:min(3, numImages)
    % Display image with corners
    subplot(1, 3, i);
    imshow(grayImages{i});
    hold on;
    
    % Make sure we have corners to display
    if cornerCounts(i) > 0
        % Plot the strongest corners (up to 100)
        plot(allCorners{i}.selectStrongest(min(100, cornerCounts(i))));
    end
    title(sprintf('Image %d: %d Corners', i, cornerCounts(i)));
    hold off;
end
sgtitle('Harris Corner Distribution on LSC Mural Images');

% Check if we have enough corners in all images
if any(cornerCounts < 10)
    warning('Some images have very few corners detected. This may affect panorama creation.');
    
    % Try one more approach for problem images - apply histogram equalization
    for i = 1:numImages
        if cornerCounts(i) < 10
            fprintf('Applying histogram equalization to image %d to improve corner detection...\n', i);
            enhancedImage = histeq(grayImages{i});
            corners = detectHarrisFeatures(enhancedImage, 'MinQuality', minQuality, 'FilterSize', filterSize);
            allCorners{i} = corners;
            cornerCounts(i) = corners.Count;
            fprintf('  After enhancement: %d corners detected\n', corners.Count);
        end
    end
end

%% 4. Feature Extraction and Matching with robust error handling
% Initialize variables
tforms = cell(numImages, 1);
tforms{1} = projective2d(eye(3)); % Identity transform for the first image

% Initialize for feature matching visualization
matchedPoints = cell(numImages-1, 2);
matchCounts = zeros(numImages-1, 1);

% Process each pair of images
for i = 2:numImages
    fprintf('Processing image pair %d/%d\n', i-1, i);
    
    % Make sure we have corners in both images
    if cornerCounts(i-1) == 0 || cornerCounts(i) == 0
        warning('No corners detected in one of the images. Using identity transform.');
        tforms{i} = tforms{i-1};
        continue;
    end
    
    % Extract features from previous image
    try
        [features1, validPoints1] = extractFeatures(grayImages{i-1}, allCorners{i-1});
    catch
        warning('Feature extraction failed for image %d. Using identity transform.', i-1);
        tforms{i} = tforms{i-1};
        continue;
    end
    
    % Extract features from current image
    try
        [features2, validPoints2] = extractFeatures(grayImages{i}, allCorners{i});
    catch
        warning('Feature extraction failed for image %d. Using identity transform.', i);
        tforms{i} = tforms{i-1};
        continue;
    end
    
    % Match features between previous and current image
    indexPairs = matchFeatures(features1, features2, 'Unique', true, 'MaxRatio', 0.8);
    
    % Check if we have enough matches
    if size(indexPairs, 1) < 4
        warning('Not enough feature matches between images %d and %d. Using identity transform.', i-1, i);
        tforms{i} = tforms{i-1};
        continue;
    end
    
    % Get matched points
    matchedPoints1 = validPoints1(indexPairs(:,1));
    matchedPoints2 = validPoints2(indexPairs(:,2));
    
    % Store for visualization
    matchedPoints{i-1, 1} = matchedPoints1;
    matchedPoints{i-1, 2} = matchedPoints2;
    matchCounts(i-1) = size(indexPairs, 1);
    
    fprintf('Found %d matching points\n', size(indexPairs, 1));
    
    % Visualize matches for the first pair
    if i == 2
        figure;
        showMatchedFeatures(grayImages{i-1}, grayImages{i}, matchedPoints1, matchedPoints2, 'montage');
        title(sprintf('Feature Matches Between Images %d and %d', i-1, i));
    end
    
    % Estimate geometric transformation
    try
        % Use RANSAC for robust transformation estimation
        [tforms{i}, inlierIdx] = estimateGeometricTransform2D(matchedPoints2, matchedPoints1, ...
            'projective', 'Confidence', 95.0, 'MaxNumTrials', 5000, 'MaxDistance', 5);
        
        % Show inlier matches
        fprintf('Found %d inliers\n', sum(inlierIdx));
        
        % Check if we have enough inliers
        if sum(inlierIdx) < 3
            warning('Not enough inliers. Using affine transform instead.');
            [tforms{i}, inlierIdx] = estimateGeometricTransform2D(matchedPoints2, matchedPoints1, ...
                'affine', 'Confidence', 90.0, 'MaxNumTrials', 5000, 'MaxDistance', 8);
        end
        
        % Combine with previous transformation
        tforms{i}.T = tforms{i}.T * tforms{i-1}.T;
        
        % Check for potential singularity in the transformation matrix
        if abs(det(tforms{i}.T)) < 1e-10
            warning('Transformation matrix is close to singular. Adding regularization.');
            tforms{i}.T = tforms{i}.T + eye(3) * 1e-6;
        end
    catch e
        % Handle transformation estimation errors
        warning('Transform estimation failed between images %d and %d: %s', i-1, i, e.message);
        fprintf('Using simpler similarity transform as fallback\n');
        
        try
            % Try a simpler transformation model
            [tforms{i}, ~] = estimateGeometricTransform2D(matchedPoints2, matchedPoints1, ...
                'similarity', 'Confidence', 90.0, 'MaxNumTrials', 2000, 'MaxDistance', 10);
            tforms{i}.T = tforms{i}.T * tforms{i-1}.T;
        catch
            fprintf('Fallback also failed. Using previous transform.\n');
            tforms{i} = tforms{i-1};
        end
    end
end

%% 5. Calculate panorama bounds
% Initialize variables
imageSize = zeros(numImages, 2);
for i = 1:numImages
    imageSize(i,:) = size(grayImages{i});
end

% Compute the output limits for each transform
xlim = zeros(numImages, 2);
ylim = zeros(numImages, 2);

for i = 1:numImages
    [xlim(i,:), ylim(i,:)] = outputLimits(tforms{i}, [1 imageSize(i,2)], [1 imageSize(i,1)]);
end

% Find the minimum and maximum output limits
xMin = min([1; xlim(:)]);
xMax = max([max(imageSize(:,2)); xlim(:)]);

yMin = min([1; ylim(:)]);
yMax = max([max(imageSize(:,1)); ylim(:)]);

% Compute the width and height of the panorama
width = round(xMax - xMin);
height = round(yMax - yMin);

% Check for unreasonable dimensions (failed transformations)
maxImageWidth = max(imageSize(:,2));
maxImageHeight = max(imageSize(:,1));

if width > 5 * maxImageWidth || height > 5 * maxImageHeight || width <= 0 || height <= 0
    warning('Panorama dimensions are unreasonable (%d x %d). Applying constraints.', width, height);
    % Use a more conservative approach based on the number of images
    width = min(max(width, maxImageWidth), 3 * maxImageWidth);
    height = min(max(height, maxImageHeight), 3 * maxImageHeight);
    
    % Update limits
    xMax = xMin + width;
    yMax = yMin + height;
end

fprintf('Panorama dimensions: %d x %d\n', width, height);

% Check if panorama is too large for memory
maxSize = 30000 * 20000; % Some reasonable limit
if width * height > maxSize
    warning('Panorama too large. Downscaling by 50%%.');
    width = round(width * 0.5);
    height = round(height * 0.5);
    
    % Update limits
    xMax = xMin + width;
    yMax = yMin + height;
end

% Create a reference object defining the panorama bounds
xLimits = [xMin xMax];
yLimits = [yMin yMax];
panoramaView = imref2d([height width], xLimits, yLimits);

%% 6. Warp and blend images 
% Create a blank canvas for the panorama
panorama = uint8(zeros([height width 3]));

% Process images in sequential order
for i = 1:numImages
    fprintf('Warping and blending image %d/%d\n', i, numImages);
    
    try
        % Warp the current image into the panorama space
        warpedImage = imwarp(images{i}, tforms{i}, 'OutputView', panoramaView);
        
        % Create a mask for the warped image
        mask = imwarp(ones(imageSize(i,1), imageSize(i,2), 'logical'), tforms{i}, 'OutputView', panoramaView);
        
        % Make sure mask is logical
        mask = logical(mask);
        
        % Get current panorama mask (where we already have content)
        existingMask = (panorama(:,:,1) > 0) | (panorama(:,:,2) > 0) | (panorama(:,:,3) > 0);
        
        % Find overlap region
        overlapMask = existingMask & mask;
        
        % Create temporary panorama for this iteration
        newPanorama = panorama;
        
        % Apply blending for each color channel
        for c = 1:3
            % Get current panorama channel
            currentChannel = newPanorama(:,:,c);
            
            % Get warped image channel
            warpedChannel = warpedImage(:,:,c);
            
            % Add non-overlapping regions from warped image
            currentChannel(mask & ~existingMask) = warpedChannel(mask & ~existingMask);
            
            % Blend overlap regions (50% from each)
            if any(overlapMask(:))
                % Get pixels in overlap region
                overlapPanorama = double(currentChannel(overlapMask));
                overlapWarped = double(warpedChannel(overlapMask));
                
                % Blend pixels in overlap region
                blendedPixels = uint8((overlapPanorama + overlapWarped) / 2);
                
                % Replace overlap pixels with blended values
                currentChannel(overlapMask) = blendedPixels;
            end
            
            % Update the channel in the new panorama
            newPanorama(:,:,c) = currentChannel;
        end
        
        % Update the panorama
        panorama = newPanorama;
        
        % Display intermediate result
        if mod(i, 3) == 0 || i == numImages
            figure;
            imshow(panorama);
            title(['Panorama after adding image ' num2str(i)]);
        end
    catch e
        warning('Error warping image %d: %s', i, e.message);
        fprintf('Skipping this image and continuing with the next one.\n');
    end
end

%% 7. Clean up the panorama (crop black borders)
% Find the non-black region of the panorama
mask = (panorama(:,:,1) > 0) | (panorama(:,:,2) > 0) | (panorama(:,:,3) > 0);

% Check if we have any content
if ~any(mask(:))
    error('Panorama creation failed completely. No content in the final image.');
end

% Find the bounding box of the non-black region
stats = regionprops(mask, 'BoundingBox');
if ~isempty(stats)
    bbox = round(stats(1).BoundingBox);
    
    % Crop the panorama to remove black borders
    panorama = imcrop(panorama, bbox);
    
    % Handle case where panorama is empty after cropping
    if all(panorama(:) == 0)
        warning('Cropping removed all content. Using original panorama.');
        panorama = uint8(zeros([height width 3]));
        
        % Just stitch images side by side as a last resort
        fprintf('Creating a simplified panorama by placing images side by side...\n');
        currentPos = 1;
        for i = 1:numImages
            img = imresize(images{i}, [height, NaN]);
            imgWidth = size(img, 2);
            
            if currentPos + imgWidth <= width
                panorama(:, currentPos:currentPos+imgWidth-1, :) = img;
                currentPos = currentPos + round(imgWidth * 0.7); % 30% overlap
            end
        end
    end
else
    warning('Could not detect content region for cropping.');
end

%% 8. Display and save the final result
figure;
imshow(panorama);
title('LSC Mural Panorama (Final Result)');

% Save the result
imwrite(panorama, 'lsc_panorama_final.jpeg');
fprintf('Panorama saved as lsc_panorama_final.jpeg\n');

%% 9. Performance Analysis
% Print feature matching statistics
fprintf('\nFeature Matching Statistics:\n');
fprintf('---------------------------\n');
fprintf('Image Pair | Corners 1 | Corners 2 | Matches | Match %%\n');
for i = 1:numImages-1
    if cornerCounts(i) > 0 && cornerCounts(i+1) > 0
        matchPercent = 100 * matchCounts(i) / min(cornerCounts(i), cornerCounts(i+1));
        fprintf('  %d - %d   |   %5d   |   %5d   |  %5d  | %6.2f%%\n', ...
            i, i+1, cornerCounts(i), cornerCounts(i+1), matchCounts(i), matchPercent);
    else
        fprintf('  %d - %d   |   %5d   |   %5d   |  %5d  | N/A (no corners)\n', ...
            i, i+1, cornerCounts(i), cornerCounts(i+1), matchCounts(i));
    end
end

fprintf('\nLSC Mural Panorama Creation Complete!\n');