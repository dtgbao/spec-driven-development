import unittest

from cloudsdk import azure, gcs, s3


class CloudSdkTests(unittest.TestCase):
    def test_s3(self):
        c = s3.S3Client(aws_access_key_id="id", aws_secret_access_key="secret", region_name="eu-west-1")
        c.put_object(Bucket="b", Key="k", Body=b"1", IfNoneMatch="*")
        with self.assertRaises(s3.ClientError) as e:
            c.put_object(Bucket="b", Key="k", Body=b"2", IfNoneMatch="*")
        self.assertEqual(e.exception.response["ResponseMetadata"]["HTTPStatusCode"], 412)
        self.assertEqual(c.get_object(Bucket="b", Key="k")["Body"], b"1")
        c.faults = [503]
        with self.assertRaisesRegex(s3.ClientError, "SlowDown"):
            c.get_object(Bucket="b", Key="k")

    def test_gcs(self):
        c = gcs.Client(project="p", credentials={})
        blob = c.bucket("b").blob("k")
        blob.upload_from_string(b"1", content_type="image/png", if_generation_match=0)
        with self.assertRaises(gcs.PreconditionFailed):
            blob.upload_from_string(b"2", if_generation_match=0)
        self.assertEqual(blob.download_as_bytes(), b"1")
        c.faults = [503]
        with self.assertRaises(gcs.ServiceUnavailable):
            blob.download_as_bytes()
        c.faults = [502]  # a status with no class
        with self.assertRaises(gcs.GoogleAPICallError) as e:
            blob.download_as_bytes()
        self.assertEqual(e.exception.code, 502)

    def test_azure(self):
        c = azure.BlobServiceClient("https://account.example.invalid", credential="secret")
        blob = c.get_blob_client("b", "k")
        blob.upload_blob(b"1")
        with self.assertRaises(azure.ResourceExistsError):
            blob.upload_blob(b"2")
        self.assertEqual(blob.download_blob(), b"1")
        c.faults = ["timeout"]
        with self.assertRaises(TimeoutError):
            blob.download_blob()
