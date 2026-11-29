import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import unittest
import textwrap
import captions


class CaptionTests(unittest.TestCase):
    def test_legacy_segments_keep_measured_boundaries_and_all_words(self):
        text = 'The shared dictionary stores read and write vectors. Different transformations reuse these components by changing their strengths.'
        cues = captions.caption_cues([{'start':230.5,'end':242.25,'text':text}])
        self.assertEqual(' '.join(c[2] for c in cues), text)
        self.assertEqual(cues[0][0],230.5)
        self.assertEqual(cues[-1][1],242.25)
        self.assertTrue(all(len(textwrap.wrap(c[2], 42)) <= 2 and c[1]>c[0] for c in cues))
        self.assertTrue(all(a[1]<=b[0] for a,b in zip(cues,cues[1:])))

    def test_word_times_preserve_silence_and_sentence_breaks(self):
        words=[{'start':1,'end':1.5,'word':' Hello.'},{'start':4,'end':4.5,'word':' Shared'},{'start':4.6,'end':5,'word':' hubs.'}]
        cues=captions.caption_cues([{'start':0,'end':10,'text':'Hello. Shared hubs.','words':words}])
        self.assertEqual(cues, [(1,1.5,'Hello.'),(4,5,'Shared hubs.')])

    def test_word_tokens_keep_number_and_contraction_punctuation(self):
        words=[{'start':k,'end':k+.5,'word':w} for k,w in enumerate([' 8',',192'," isn", "'t", ' small.'])]
        cues=captions.caption_cues([{'start':0,'end':5,'text':"8,192 isn't small.",'words':words}])
        self.assertEqual(' '.join(c[2] for c in cues), "8,192 isn't small.")

    def test_cues_do_not_cross_overlapping_segment_boundaries(self):
        cues=captions.caption_cues([{'start':1,'end':4,'text':'First phrase'}, {'start':3,'end':5,'text':'Next phrase'}])
        self.assertLessEqual(cues[0][1],cues[1][0])

    def test_webvtt_escapes_text_and_handles_hour_rollover(self):
        result=captions.webvtt([{'start':3599.9996,'end':3602,'text':'<script> & useful words'}])
        self.assertTrue(result.startswith('WEBVTT\n\n'))
        self.assertIn('01:00:00.000 --> 01:00:02.000', result)
        self.assertIn('&lt;script&gt; &amp;',result)
        self.assertNotIn('<script>',result)

    def test_invalid_or_empty_speech_does_not_emit_cues(self):
        self.assertEqual(captions.caption_cues([{'start':2,'end':1,'text':'invalid'},{'start':0,'end':1,'text':''},{'start':float('nan'),'end':3,'text':'invalid'}]),[])


if __name__=='__main__': unittest.main()
