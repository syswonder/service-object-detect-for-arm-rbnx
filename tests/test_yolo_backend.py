import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
import numpy as np
from rbnx_object_detect_for_arm.vision import YoloDetector, VlmDetector

class BackendTests(unittest.TestCase):
    def test_roi_restores_original_pixel_coordinates_and_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            weights=Path(temp)/'x.onnx';weights.touch()
            detector=YoloDetector({'yolo_model_path':str(weights),'min_confidence':.5,
                'yolo_roi_px':[10,20,100,90],'yolo_class_aliases_json':'{"测试":"example"}', 'selection':'leftmost'})
            class Runner:
                def predict(self,image,confidence):
                    self.shape=image.shape
                    return [{'label':'example','confidence':.9,'grasp_geometry':'flat_top','top_corners_px':[[1,2],[11,2],[11,12],[1,12]]},
                            {'label':'example','confidence':.8,'grasp_geometry':'flat_top','top_corners_px':[[31,2],[41,2],[41,12],[31,12]]}]
            runner=Runner();detector.model=runner
            result=detector.detect({'image':np.zeros((100,120,3),np.uint8)},'测试')
            self.assertEqual(runner.shape,(70,90,3))
            self.assertEqual(result['top_corners_px'][0],[11,22])
            self.assertEqual(result['grasp_geometry'],'flat_top')
            self.assertTrue(result['found'])

    def test_unique_does_not_silently_choose_one_of_two_objects(self):
        from rbnx_object_detect_for_arm.vision import choose_detection
        self.assertFalse(choose_detection([{},{}],'unique')['found'])

    def test_invalid_roi_and_imgsz(self):
        for cfg in ({'yolo_imgsz':641},{'yolo_roi_px':[0,1,2]},{'yolo_iou':0}):
            with self.assertRaises(ValueError):YoloDetector(cfg)

    def test_vlm_ignores_yolo_configuration(self):
        config={'yolo_model_path':'not-used.onnx','yolo_roi_px':[1,2,3,4]}
        self.assertIs(VlmDetector(config).config,config)


class CaptureClockTests(unittest.TestCase):
    def frame(self, stamp=1000.01, uncertainty=.02):
        import cv2,base64
        jpeg=cv2.imencode('.jpg',np.zeros((12,16,3),np.uint8))[1].tobytes()
        return {'age_s':0.,'camera_key':'fixture','mime_type':'image/jpeg',
                'jpeg_base64':base64.b64encode(jpeg).decode(),'captured_at_unix_s':stamp,
                'timestamp_uncertainty_s':uncertainty,'frame_id':'1'}

    def capture(self, frame):
        from unittest.mock import Mock
        from rbnx_object_detect_for_arm.vision import Camera
        client=Mock();client.call.return_value=frame
        camera=Camera({'camera_max_frame_age_s':3.,'camera_clock_skew_tolerance_s':0.},client)
        with patch('rbnx_object_detect_for_arm.vision.time.time',return_value=1000.):
            return camera.capture({'camera_key':'fixture','image_size':[16,12]})

    def test_bounded_clock_uncertainty_supported_without_global_clock_tolerance(self):
        self.assertEqual(self.capture(self.frame())['capture_time_uncertainty_s'],.02)

    def test_uncertainty_does_not_make_expired_capture_fresh(self):
        with self.assertRaisesRegex(ValueError,'STALE_OBSERVATION'):
            self.capture(self.frame(stamp=996.,uncertainty=.1))

    def test_invalid_uncertainty_rejected(self):
        for value in (True,-1,float('nan'),2):
            with self.assertRaisesRegex(ValueError,'clock uncertainty'):
                self.capture(self.frame(uncertainty=value))

if __name__=='__main__':unittest.main()
