import requests


class SponsorBlock:
    def __init__(self, video: str):
        self.video = video
        self.categories = ["sponsor", "selfpromo", "interaction", "intro", "outro", "preview", "music_offtopic", "poi_highlight"]
        self.url = f"https://sponsor.ajay.app/api/skipSegments"
        self.segments = []


    def get_segments(self) -> list[tuple[str, float, float]]:
        """
        Get sponsor segments from SponsorBlock API
        """
        
        try:
            if 'youtu' not in self.video: raise ValueError('incompatible link passed to sponsorblock')
            self.video_id = self.video.split('/')[-1].split('?v=')[-1].split('&')[0]
            params = {"videoID" : self.video_id, "category" : self.categories}
            response = requests.get(self.url, params=params, timeout=5)
            
            self.segments = []
            
            for seg in response.json():
                self.segments.append({"category": seg['category'], "start": seg['segment'][0], "end": seg['segment'][1]})
            return self.segments
            
        except Exception as e:
            from addons import pprint_exc
            pprint_exc(e)
            return self.segments
